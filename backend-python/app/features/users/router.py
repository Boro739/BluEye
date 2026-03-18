from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.features.users.schemas import UserCreate, UserResponse, UserUpdate
from app.features.users.service import (
    create_user,
    delete_user,
    get_user_by_id,
    list_users,
    update_user,
)

router = APIRouter()


@router.post("/api/v1/users", response_model=UserResponse, status_code=201)
async def create_user_v1(body: UserCreate, db: AsyncSession = Depends(get_db)):
    try:
        user = await create_user(
            db=db,
            name=body.name,
            email=body.email,
            city=body.city,
            lat=body.lat,
            lon=body.lon,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc

    return user


@router.get("/api/v1/users", response_model=list[UserResponse])
async def list_users_v1(limit: int = 30, offset: int = 0, db: AsyncSession = Depends(get_db)):
    return await list_users(db, limit, offset)


@router.get("/api/v1/users/{user_id}", response_model=UserResponse)
async def get_user_v1(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/api/v1/users/{user_id}", response_model=UserResponse)
async def update_user_v1(user_id: int, body: UserUpdate, db: AsyncSession = Depends(get_db)):
    try:
        user = await update_user(
            db=db,
            user_id=user_id,
            name=body.name,
            email=body.email,
            city=body.city,
            lat=body.lat,
            lon=body.lon,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/api/v1/users/{user_id}", status_code=204)
async def delete_user_v1(user_id: int, db: AsyncSession = Depends(get_db)):
    deleted_rows = await delete_user(db, user_id)
    if deleted_rows == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return None
