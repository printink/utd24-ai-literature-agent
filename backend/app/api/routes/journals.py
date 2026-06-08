from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.journal import JournalCoverageItem, JournalCoverageResponse, JournalIssueOptionsResponse, JournalListResponse
from app.services.journal_options_service import (
    JournalOptionsNotFoundError,
    JournalOptionsUnavailableError,
    get_journal_issue_options,
    list_journal_coverage,
    refresh_journal_coverage,
)
from app.services.journal_service import list_journals_with_session

router = APIRouter()


@router.get("/journals", response_model=JournalListResponse, summary="List journals")
def get_journals(db: Session = Depends(get_db)) -> JournalListResponse:
    try:
        items = list_journals_with_session(db)
        return JournalListResponse(items=items, total=len(items))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch journals.") from exc


@router.get(
    "/journals/{journal_id}/issue-options",
    response_model=JournalIssueOptionsResponse,
    summary="Get available years, volumes, and issues for a journal",
)
def get_journal_options(
    journal_id: int,
    year: int | None = Query(default=None, ge=1900, le=2100),
    db: Session = Depends(get_db),
) -> JournalIssueOptionsResponse:
    try:
        return get_journal_issue_options(db, journal_id=journal_id, year=year)
    except JournalOptionsNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except JournalOptionsUnavailableError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch journal issue options.") from exc


@router.get("/journals/coverage", response_model=JournalCoverageResponse, summary="List journal coverage summary")
def get_journal_coverage(db: Session = Depends(get_db)) -> JournalCoverageResponse:
    try:
        return list_journal_coverage(db)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch journal coverage.") from exc


@router.post(
    "/journals/{journal_id}/coverage/refresh",
    response_model=JournalCoverageItem,
    summary="Refresh latest available issue metadata for a journal",
)
def refresh_coverage(journal_id: int, db: Session = Depends(get_db)) -> JournalCoverageItem:
    try:
        return refresh_journal_coverage(db, journal_id=journal_id)
    except JournalOptionsNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except JournalOptionsUnavailableError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to refresh journal coverage.") from exc
