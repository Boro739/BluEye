from fastapi import HTTPException, APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.auth import get_current_user
from app.features.alerts.service import get_alerts, get_alert_by_id, create_alert, get_alerts_with_siat
from app.features.alerts.schemas import AlertSummary, AlertDetail, AlertCreate, AlertWithSIAT, OneCallAlertsResponse
from app.features.alerts.openweather_service import fetch_onecall_alerts
from app.middleware.api_key_auth import verify_api_key

router = APIRouter()


@router.post("/api/v1/alerts", response_model=AlertDetail, status_code=201,
             dependencies=[Depends(verify_api_key)])
async def create_alert_v1(body: AlertCreate, db: AsyncSession = Depends(get_db)):
    """Create a new alert. Protected by X-API-Key (internal/admin use)."""
    alert = await create_alert(
        db=db,
        level=body.level, score=body.score, title=body.title, short=body.short,
        lat=body.lat, lon=body.lon, factors=body.factors, recommendations=body.recommendations,
    )
    return alert


@router.get("/api/v1/alerts/active", response_model=list[AlertWithSIAT])
async def list_alerts_with_siat(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Alerts enriched with the authenticated user's current SIAT-CT level."""
    return await get_alerts_with_siat(db, current_user["id"], limit, offset)


@router.get("/api/v1/alerts", response_model=list[AlertSummary])
async def list_alerts_v1(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return await get_alerts(db, limit, offset)


@router.get("/api/v1/alerts/weather", response_model=OneCallAlertsResponse)
async def list_weather_alerts_v1(
    lat: float,
    lon: float,
    exclude: str | None = "minutely,daily",
    _: None = Depends(verify_api_key),
):
    return await fetch_onecall_alerts(lat=lat, lon=lon, exclude=exclude)


@router.get("/api/v1/alerts/{id}", response_model=AlertDetail)
async def list_alert_v1(id: str, db: AsyncSession = Depends(get_db)):
    alert = await get_alert_by_id(db, id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


# Legacy unversioned routes
@router.get("/alerts", response_model=list[AlertSummary])
async def list_alerts(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return await get_alerts(db, limit, offset)


@router.get("/alerts/{id}", response_model=AlertDetail)
async def list_alert(id: str, db: AsyncSession = Depends(get_db)):
    alert = await get_alert_by_id(db, id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
