from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.schemas.init import UTD24InitResponse
from app.services.journal_service import init_utd24_journals_with_session

router = APIRouter()


@router.post("/init/utd24", response_model=UTD24InitResponse, summary="Initialize UTD24 journals")
def init_utd24() -> UTD24InitResponse:
    try:
        init_db()
        with SessionLocal() as session:
            inserted, updated, total = init_utd24_journals_with_session(session)
        return UTD24InitResponse(inserted=inserted, updated=updated, total=total)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to initialize UTD24 journals.") from exc
