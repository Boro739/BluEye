from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def ensure_users_table(engine: AsyncEngine):
    async with engine.begin() as conn:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id            BIGSERIAL PRIMARY KEY,
                name          VARCHAR(120) NOT NULL,
                email         VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255),
                role          VARCHAR(20) NOT NULL DEFAULT 'user',
                city          VARCHAR(120),
                lat           DOUBLE PRECISION,
                lon           DOUBLE PRECISION,
                created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """))
        # Add columns if the table already existed without them
        await conn.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255),
            ADD COLUMN IF NOT EXISTS role VARCHAR(20) NOT NULL DEFAULT 'user'
        """))


async def register_user(
    db: AsyncSession,
    name: str,
    email: str,
    password_hash: str,
    city: str | None,
    lat: float | None,
    lon: float | None,
):
    result = await db.execute(
        text("""
            INSERT INTO users (name, email, password_hash, city, lat, lon)
            VALUES (:name, :email, :password_hash, :city, :lat, :lon)
            RETURNING id, name, email, city, lat, lon, role, created_at, updated_at
        """),
        {"name": name, "email": email, "password_hash": password_hash,
         "city": city, "lat": lat, "lon": lon},
    )
    await db.commit()
    return result.mappings().first()


async def get_user_by_email(db: AsyncSession, email: str):
    result = await db.execute(
        text("SELECT id, name, email, password_hash, role, city, lat, lon, created_at, updated_at FROM users WHERE email = :email LIMIT 1"),
        {"email": email},
    )
    return result.mappings().first()


# Keep legacy create_user for any existing callers (no password)
async def create_user(db: AsyncSession, name: str, email: str, city: str | None, lat: float | None, lon: float | None):
    result = await db.execute(
        text("""
            INSERT INTO users (name, email, city, lat, lon)
            VALUES (:name, :email, :city, :lat, :lon)
            RETURNING id, name, email, city, lat, lon, role, created_at, updated_at
        """),
        {"name": name, "email": email, "city": city, "lat": lat, "lon": lon},
    )
    await db.commit()
    return result.mappings().first()


async def list_users(db: AsyncSession, limit: int, offset: int):
    result = await db.execute(
        text("""
            SELECT id, name, email, city, lat, lon, role, created_at, updated_at
            FROM users ORDER BY created_at DESC LIMIT :limit OFFSET :offset
        """),
        {"limit": limit, "offset": offset},
    )
    return result.mappings().all()


async def get_user_by_id(db: AsyncSession, user_id: int):
    result = await db.execute(
        text("""
            SELECT id, name, email, city, lat, lon, role, created_at, updated_at
            FROM users WHERE id = :user_id LIMIT 1
        """),
        {"user_id": user_id},
    )
    return result.mappings().first()


async def update_user(db: AsyncSession, user_id: int, fields: dict):
    if not fields:
        return await get_user_by_id(db, user_id)

    allowed = {"name", "email", "city", "lat", "lon"}
    safe = {k: v for k, v in fields.items() if k in allowed}
    set_clause = ", ".join(f"{col} = :{col}" for col in safe) + ", updated_at = NOW()"

    result = await db.execute(
        text(f"UPDATE users SET {set_clause} WHERE id = :user_id"
             " RETURNING id, name, email, city, lat, lon, role, created_at, updated_at"),
        {**safe, "user_id": user_id},
    )
    await db.commit()
    return result.mappings().first()


async def delete_user(db: AsyncSession, user_id: int):
    result = await db.execute(
        text("DELETE FROM users WHERE id = :user_id"),
        {"user_id": user_id},
    )
    await db.commit()
    return result.rowcount or 0
