from app.services.scrapers.base import BaseJournalScraper, ScrapedArticle
from app.services.scrapers.registry import (
    API_SUPPORTED_JOURNALS,
    SCRAPER_REGISTRY,
    ScraperNotFoundError,
    can_fetch_journal,
    fetch_journal_issue,
    get_registered_journal_names,
    get_scraper,
    has_registered_scraper,
)

__all__ = [
    "BaseJournalScraper",
    "ScrapedArticle",
    "API_SUPPORTED_JOURNALS",
    "SCRAPER_REGISTRY",
    "ScraperNotFoundError",
    "can_fetch_journal",
    "get_scraper",
    "fetch_journal_issue",
    "get_registered_journal_names",
    "has_registered_scraper",
]
