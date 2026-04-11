from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.core.database import get_db
from app.features.users.schemas import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)
from app.features.users.service import (
    delete_user,
    get_user_by_email,
    get_user_by_id,
    list_users,
    register_user,
    update_user,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# Auth (public)
# ---------------------------------------------------------------------------

@router.post("/api/v1/auth/register", response_model=UserResponse, status_code=201)
async def register(body: UserCreate, db: AsyncSession = Depends(get_db)):
    try:
        user = await register_user(
            db=db,
            name=body.name,
            email=body.email,
            password_hash=hash_password(body.password),
            city=body.city,
            lat=body.lat,
            lon=body.lon,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc
    return user


@router.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(body: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await get_user_by_email(db, body.email)
    if (
        user is None
        or not user.get("password_hash")
        or not verify_password(body.password, user["password_hash"])
    ):
        # Uniform 401 to avoid user enumeration
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(user["id"], user["role"])
    return {"access_token": token, "token_type": "bearer"}


@router.get("/api/v1/auth/me", response_model=UserResponse)
async def me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.patch("/api/v1/auth/me", response_model=UserResponse)
async def update_me(
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    updates = body.model_dump(include=body.model_fields_set)
    try:
        user = await update_user(db=db, user_id=current_user["id"], fields=updates)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ---------------------------------------------------------------------------
# Users admin CRUD (admin-only)
# ---------------------------------------------------------------------------

@router.get("/api/v1/users", response_model=list[UserResponse])
async def list_users_v1(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_admin),
):
    return await list_users(db, limit, offset)


@router.get("/api/v1/users/{user_id}", response_model=UserResponse)
async def get_user_v1(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    # A user may fetch their own record; admins may fetch any.
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/api/v1/users/{user_id}", response_model=UserResponse)
async def update_user_v1(
    user_id: int,
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    updates = body.model_dump(include=body.model_fields_set)
    try:
        user = await update_user(db=db, user_id=user_id, fields=updates)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/api/v1/users/{user_id}", status_code=204)
async def delete_user_v1(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_admin),
):
    deleted_rows = await delete_user(db, user_id)
    if deleted_rows == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return None
