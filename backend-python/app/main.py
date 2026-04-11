import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import app.core.firebase  # initializes Firebase on import
from app.core.config import settings
from app.core.database import engine, get_db
from app.features.alerts.router import router as alerts_router
from app.features.alerts.service import ensure_alerts_table
from app.features.chat.router import router as chat_router
from app.features.chat.service import ensure_chat_tables
from app.features.feedback.router import router as feedback_router
from app.features.feedback.service import ensure_feedback_table
from app.features.notifications.router import router as notifications_router
from app.features.notifications.service import ensure_device_tokens_table
from app.features.siat.router import router as siat_router
from app.features.siat.service import ensure_siat_tables
from app.features.sos.router import router as sos_router
from app.features.sos.service import ensure_sos_table
from app.features.users.router import router as users_router
from app.features.users.service import ensure_users_table

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_runtime()
    logger.info("Running schema bootstrap (ensure_* tables)")
    # Order matters: users first (referenced by FKs), then the rest.
    await ensure_users_table(engine)
    await ensure_alerts_table(engine)
    await ensure_sos_table(engine)
    await ensure_chat_tables(engine)
    await ensure_device_tokens_table(engine)
    await ensure_feedback_table(engine)
    await ensure_siat_tables(engine)
    logger.info("Schema bootstrap complete")
    yield
    await engine.dispose()


app = FastAPI(title="BluEye API", version="1.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def get_health():
    return {"status": "OK", "timestamp": datetime.now(), "message": "Backend running"}


@app.get("/health-db")
async def get_db_health(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "OK", "db": "reachable"}
    except Exception:
        raise HTTPException(status_code=500, detail="Database unreachable")


app.include_router(users_router)
app.include_router(alerts_router)
app.include_router(sos_router)
app.include_router(chat_router)
app.include_router(notifications_router)
app.include_router(feedback_router)
app.include_router(siat_router)
