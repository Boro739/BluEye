from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    city: str | None = Field(default=None, max_length=120)
    lat: float | None = None
    lon: float | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=120)
    lat: float | None = None
    lon: float | None = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    city: str | None
    lat: float | None
    lon: float | None
    role: str
    created_at: datetime
    updated_at: datetime
