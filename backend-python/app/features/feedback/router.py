from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_admin
from app.core.database import get_db
from app.features.feedback.schemas import FeedbackCreate, FeedbackResponse
from app.features.feedback.service import get_all_feedback, upload_feedback

router = APIRouter()


@router.post("/feedback", status_code=201)
async def load_feedback(body: FeedbackCreate, db: AsyncSession = Depends(get_db)):
    id = await upload_feedback(db, body.rating, body.email, body.message)
    return {"id": id}


@router.get("/feedback", response_model=list[FeedbackResponse])
async def show_all_feedbacks(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_admin),
):
    return await get_all_feedback(db)
