from pydantic import BaseModel, Field


class NotificationSend(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=1000)
    data: dict[str, str] | None = None


class NotificationSendToUser(NotificationSend):
    user_id: int


class NotificationResponse(BaseModel):
    success_count: int
    failure_count: int


class PushTokenCreate(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    # user_id is now derived from the JWT; this field is ignored server-side
    # and kept optional only for backward compatibility with older clients.
    user_id: int | None = None


class PushTokenDelete(BaseModel):
    token: str = Field(min_length=1, max_length=512)
