from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.update import (
    JournalClearRequest,
    JournalClearResponse,
    JournalUpdateRequest,
    JournalUpdateResponse,
)
from app.services.scrapers.base import UnsupportedIssueError
from app.services.scrapers.registry import ScraperNotFoundError, fetch_journal_issue
from app.services.update_service import JournalNotFoundError, delete_journal_articles, save_articles

import logging

logger = logging.getLogger("app.api.update")

router = APIRouter()


@router.post("/update/journal", response_model=JournalUpdateResponse, summary="Fetch and store journal issue articles")
def update_journal_issue(
    payload: JournalUpdateRequest,
    db: Session = Depends(get_db),
) -> JournalUpdateResponse:
    try:
        articles = fetch_journal_issue(
            payload.journal_name,
            payload.year,
            payload.volume,
            str(payload.issue),
        )
        inserted, updated, skipped = save_articles(db, payload.journal_name, articles)
        logger.info(
            "Journal update completed for %s with fetched=%s inserted=%s updated=%s skipped=%s",
            payload.journal_name,
            len(articles),
            inserted,
            updated,
            skipped,
        )
        return JournalUpdateResponse(
            journal_name=payload.journal_name,
            total_fetched=len(articles),
            new_inserted=inserted,
            updated=updated,
            skipped=skipped,
        )
    except JournalNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ScraperNotFoundError, UnsupportedIssueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        logger.exception("Database failure while updating journal %s", payload.journal_name)
        raise HTTPException(status_code=500, detail="Failed to save fetched articles.") from exc


@router.post("/update/journal/clear", response_model=JournalClearResponse, summary="Clear stored journal articles")
def clear_journal_articles(
    payload: JournalClearRequest,
    db: Session = Depends(get_db),
) -> JournalClearResponse:
    try:
        deleted = delete_journal_articles(
            db,
            payload.journal_name,
            year=payload.year,
            volume=payload.volume,
            issue=str(payload.issue) if payload.issue is not None else None,
        )
        return JournalClearResponse(
            journal_name=payload.journal_name,
            deleted=deleted,
            year=payload.year,
            volume=payload.volume,
            issue=payload.issue,
        )
    except JournalNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        logger.exception("Database failure while clearing journal %s", payload.journal_name)
        raise HTTPException(status_code=500, detail="Failed to clear stored journal articles.") from exc
