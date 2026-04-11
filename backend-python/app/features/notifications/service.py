import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from fastapi import HTTPException
from firebase_admin import messaging

logger = logging.getLogger(__name__)


async def ensure_device_tokens_table(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS device_tokens (
                token      VARCHAR(512) PRIMARY KEY,
                user_id    BIGINT REFERENCES users(id) ON DELETE CASCADE,
                platform   VARCHAR(20),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """))
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS device_tokens_user_idx ON device_tokens (user_id)"
        ))


async def push_token(db: AsyncSession, token: str, user_id: int | None = None):
    """Upsert a device token. If user_id is provided, the token is (re)assigned to that user."""
    await db.execute(
        text("""
            INSERT INTO device_tokens (token, user_id)
            VALUES (:token, :user_id)
            ON CONFLICT (token) DO UPDATE SET
                updated_at = NOW(),
                user_id    = COALESCE(EXCLUDED.user_id, device_tokens.user_id)
        """),
        {"token": token, "user_id": user_id},
    )
    await db.commit()


async def delete_token(db: AsyncSession, token: str) -> int:
    result = await db.execute(
        text("DELETE FROM device_tokens WHERE token = :token"),
        {"token": token},
    )
    await db.commit()
    return result.rowcount or 0


async def send_to_user(db: AsyncSession, user_id: int, title: str, body: str, data: dict[str, str] | None = None):
    """Send a targeted push to a single user's registered devices."""
    result = await db.execute(
        text("SELECT token FROM device_tokens WHERE user_id = :uid"),
        {"uid": user_id},
    )
    tokens = [r["token"] for r in result.mappings().all()]
    if not tokens:
        return {"success_count": 0, "failure_count": 0, "tokens": 0}

    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=body),
        data=data or {},
        tokens=tokens,
    )
    try:
        response = await asyncio.to_thread(messaging.send_each_for_multicast, message)
    except Exception as exc:
        logger.error("Firebase push failed for user_id=%d: %s", user_id, exc, exc_info=True)
        raise HTTPException(status_code=502, detail="Push provider error") from exc

    invalid = [tokens[i] for i, r in enumerate(response.responses) if not r.success]
    if invalid:
        await db.execute(
            text("DELETE FROM device_tokens WHERE token = ANY(:tokens ::text[])"),
            {"tokens": invalid},
        )
        await db.commit()

    return {
        "success_count": response.success_count,
        "failure_count": response.failure_count,
        "tokens": len(tokens),
    }


async def get_tokens_for_users(db: AsyncSession, user_ids: list[int]) -> dict[int, list[str]]:
    """Returns {user_id: [token, ...]} for the given user IDs."""
    if not user_ids:
        return {}
    result = await db.execute(
        text("SELECT user_id, token FROM device_tokens WHERE user_id = ANY(:ids)"),
        {"ids": user_ids},
    )
    mapping: dict[int, list[str]] = {}
    for row in result.mappings():
        mapping.setdefault(row["user_id"], []).append(row["token"])
    return mapping


async def send_all_notifications(db: AsyncSession, title: str, body: str, data: dict[str, str]):
    result = await db.execute(text("SELECT token FROM device_tokens"))
    tokens = [r["token"] for r in result.mappings().all()]

    if not tokens:
        raise HTTPException(status_code=404, detail="No tokens registered")

    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=body),
        data=data or {},
        tokens=tokens,
    )
    response = await asyncio.to_thread(messaging.send_each_for_multicast, message)

    invalid_tokens = [tokens[i] for i, r in enumerate(response.responses) if not r.success]
    if invalid_tokens:
        await db.execute(
            text("DELETE FROM device_tokens WHERE token = ANY(:tokens ::text[])"),
            {"tokens": invalid_tokens},
        )
        await db.commit()

    return {
        "success_count": response.success_count,
        "failure_count": response.failure_count,
    }
