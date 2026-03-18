from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def ensure_users_table(engine: AsyncEngine):
    async with engine.begin() as conn:
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    name VARCHAR(120) NOT NULL,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    city VARCHAR(120),
                    lat DOUBLE PRECISION,
                    lon DOUBLE PRECISION,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
        )


async def create_user(db: AsyncSession, name: str, email: str, city: str | None, lat: float | None, lon: float | None):
    result = await db.execute(
        text(
            """
            INSERT INTO users (name, email, city, lat, lon)
            VALUES (:name, :email, :city, :lat, :lon)
            RETURNING id, name, email, city, lat, lon, created_at, updated_at
            """
        ),
        {
            "name": name,
            "email": email,
            "city": city,
            "lat": lat,
            "lon": lon,
        },
    )
    await db.commit()
    return result.mappings().first()


async def list_users(db: AsyncSession, limit: int, offset: int):
    result = await db.execute(
        text(
            """
            SELECT id, name, email, city, lat, lon, created_at, updated_at
            FROM users
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
            """
        ),
        {"limit": limit, "offset": offset},
    )
    return result.mappings().all()


async def get_user_by_id(db: AsyncSession, user_id: int):
    result = await db.execute(
        text(
            """
            SELECT id, name, email, city, lat, lon, created_at, updated_at
            FROM users
            WHERE id = :user_id
            LIMIT 1
            """
        ),
        {"user_id": user_id},
    )
    return result.mappings().first()


async def update_user(
    db: AsyncSession,
    user_id: int,
    name: str | None,
    email: str | None,
    city: str | None,
    lat: float | None,
    lon: float | None,
):
    result = await db.execute(
        text(
            """
            UPDATE users
            SET
                name = COALESCE(:name, name),
                email = COALESCE(:email, email),
                city = COALESCE(:city, city),
                lat = COALESCE(:lat, lat),
                lon = COALESCE(:lon, lon),
                updated_at = NOW()
            WHERE id = :user_id
            RETURNING id, name, email, city, lat, lon, created_at, updated_at
            """
        ),
        {
            "user_id": user_id,
            "name": name,
            "email": email,
            "city": city,
            "lat": lat,
            "lon": lon,
        },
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
