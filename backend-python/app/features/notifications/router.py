from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user, require_admin
from app.core.database import get_db
from app.features.notifications.schemas import (
    NotificationResponse,
    NotificationSend,
    NotificationSendToUser,
    PushTokenCreate,
    PushTokenDelete,
)
from app.features.notifications.service import (
    delete_token,
    push_token,
    send_all_notifications,
    send_to_user,
)
from app.middleware.api_key_auth import verify_api_key

router = APIRouter()


# ---------------------------------------------------------------------------
# Device tokens — authenticated: a user can only register tokens for themselves
# ---------------------------------------------------------------------------

@router.post("/api/v1/push-token", status_code=201)
async def save_token(
    body: PushTokenCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Register or update a push token for the authenticated user."""
    await push_token(db, body.token, current_user["id"])
    return {"message": "Token saved", "user_id": current_user["id"]}


@router.delete("/api/v1/push-token", status_code=200)
async def remove_token(
    body: PushTokenDelete,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    deleted = await delete_token(db, body.token)
    return {"deleted": deleted}


# Legacy unversioned route — kept for backwards compatibility but now authenticated.
@router.post("/push-token", status_code=201, include_in_schema=False)
async def save_token_legacy(
    body: PushTokenCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    await push_token(db, body.token, current_user["id"])
    return {"message": "Token saved"}


# ---------------------------------------------------------------------------
# Broadcast push (admin-only, legacy)
# ---------------------------------------------------------------------------

@router.post("/notifications/send-all", response_model=NotificationResponse)
async def send_notifications(
    body: NotificationSend,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_api_key),
):
    return await send_all_notifications(db, body.title, body.body, body.data)


# ---------------------------------------------------------------------------
# Targeted push (admin-only, per-user)
# ---------------------------------------------------------------------------

@router.post("/api/v1/notifications/send-to-user")
async def send_notification_to_user(
    body: NotificationSendToUser,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_api_key),
):
    result = await send_to_user(db, body.user_id, body.title, body.body, body.data)
    if result["tokens"] == 0:
        raise HTTPException(status_code=404, detail="No tokens for this user")
    return result
