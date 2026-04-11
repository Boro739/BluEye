import json
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def ensure_alerts_table(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "pgcrypto"'))
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS alerts (
                id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                timestamp       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                level           INT  NOT NULL,
                score           INT  NOT NULL,
                title           VARCHAR(255) NOT NULL,
                short           VARCHAR(500) NOT NULL,
                lat             DOUBLE PRECISION NOT NULL,
                lon             DOUBLE PRECISION NOT NULL,
                factors         JSONB NOT NULL DEFAULT '[]'::jsonb,
                recommendations JSONB NOT NULL DEFAULT '[]'::jsonb
            )
        """))
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS alerts_timestamp_idx ON alerts (timestamp DESC)"
        ))


async def get_alerts(db: AsyncSession, limit: int, offset: int):
    result = await db.execute(
        text("""
            SELECT id, timestamp, level, score, title, short
            FROM alerts ORDER BY timestamp DESC
            LIMIT :limit OFFSET :offset
        """),
        {"limit": limit, "offset": offset},
    )
    return result.mappings().all()


async def get_alert_by_id(db: AsyncSession, id):
    result = await db.execute(
        text("SELECT * FROM alerts WHERE id = :id LIMIT 1"),
        {"id": id},
    )
    return result.mappings().first()


async def create_alert(
    db: AsyncSession,
    level: int, score: int, title: str, short: str,
    lat: float, lon: float, factors: list, recommendations: list,
):
    result = await db.execute(
        text("""
            INSERT INTO alerts (level, score, title, short, lat, lon, factors, recommendations)
            VALUES (:level, :score, :title, :short, :lat, :lon,
                    CAST(:factors AS jsonb), CAST(:recommendations AS jsonb))
            RETURNING id, timestamp, level, score, title, short, lat, lon, factors, recommendations
        """),
        {
            "level": level, "score": score, "title": title, "short": short,
            "lat": lat, "lon": lon,
            "factors": json.dumps(factors),
            "recommendations": json.dumps(recommendations),
        },
    )
    await db.commit()
    return result.mappings().first()


async def get_alerts_with_siat(db: AsyncSession, user_id: int | None, limit: int, offset: int):
    """Alerts enriched with the requesting user's current SIAT-CT level."""
    alerts = await get_alerts(db, limit, offset)
    siat_level, siat_color = None, None

    if user_id is not None:
        row = await db.execute(
            text("SELECT current_level, siat_color FROM user_alert_states WHERE user_id = :uid"),
            {"uid": user_id},
        )
        state = row.mappings().first()
        if state:
            siat_level = state["current_level"]
            siat_color = state["siat_color"]

    return [{**dict(a), "siat_level": siat_level, "siat_color": siat_color} for a in alerts]
