"""Service layer for backend business logic."""

from app.services.scrapers import fetch_journal_issue

__all__ = ["fetch_journal_issue"]
