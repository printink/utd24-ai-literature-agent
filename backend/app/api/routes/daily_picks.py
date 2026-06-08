from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.daily_pick import DailyPickResponse
from app.services.daily_pick_service import get_daily_pick

router = APIRouter()


@router.get("/daily-picks/today", response_model=DailyPickResponse, summary="Get today's daily pick")
def get_today_daily_pick(db: Session = Depends(get_db)) -> DailyPickResponse:
    try:
        return get_daily_pick(db)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch daily pick.") from exc
