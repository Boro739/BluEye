from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# SSL is required for managed Postgres (Neon, Railway, Supabase, RDS, etc.)
# but local docker/dev Postgres won't have it. Toggle via URL host heuristic.
_needs_ssl = any(
    host in _url
    for host in ("neon.tech", "railway.app", "supabase.co", "amazonaws.com", "aiven.io")
)

engine = create_async_engine(
    _url,
    echo=False,
    connect_args={"ssl": "require"} if _needs_ssl else {},
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
