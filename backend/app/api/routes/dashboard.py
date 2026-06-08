from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.dashboard import DashboardOverviewResponse
from app.services.dashboard_service import get_dashboard_overview

router = APIRouter()


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse, summary="Get dashboard overview")
def get_overview(db: Session = Depends(get_db)) -> DashboardOverviewResponse:
    try:
        return get_dashboard_overview(db)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch dashboard overview.") from exc
