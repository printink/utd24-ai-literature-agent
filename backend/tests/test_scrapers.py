from app.services.scrapers.base import BaseJournalScraper
from app.services.scrapers.misq import MISQScraper
from app.services.scrapers.registry import (
    API_SUPPORTED_JOURNALS,
    SCRAPER_REGISTRY,
    ScraperNotFoundError,
    can_fetch_journal,
    fetch_journal_issue,
    get_scraper,
)


class FailingScraper(BaseJournalScraper):
    journal_name = "Failing Journal"

    def get_issue_source(self, *, year: int, volume: str, issue: str):
        return [
            {"title": "Valid Article", "authors": "A. Author", "published_date": "2025-01-01"},
            {"authors": "Missing Title"},
        ]



def test_registry_contains_expected_scrapers_and_api_support():
    assert "MIS Quarterly" in SCRAPER_REGISTRY
    assert "MISQ" in SCRAPER_REGISTRY
    assert get_scraper("MISQ").journal_name == "MIS Quarterly"
    assert "MIS Quarterly" in API_SUPPORTED_JOURNALS
    assert can_fetch_journal("Information Systems Research") is True



def test_misq_scraper_returns_normalized_articles_from_fixture_mode():
    scraper = MISQScraper(use_live_requests=False, sleep_enabled=False, use_crossref_enrichment=False)

    items = scraper.fetch_issue(2025, "49", "1")

    assert len(items) >= 5
    assert set(items[0].keys()) == {
        "journal_name",
        "title",
        "authors",
        "abstract",
        "article_url",
        "doi",
        "keywords",
        "year",
        "volume",
        "issue",
        "published_date",
    }
    assert items[0]["journal_name"] == "MIS Quarterly"
    assert items[0]["year"] == 2025
    assert items[0]["volume"] == "49"
    assert items[0]["issue"] == "1"
    assert items[0]["abstract"]



def test_fetch_journal_issue_raises_for_unknown_journal():
    try:
        fetch_journal_issue("Unknown Journal", 2025, "1", "1")
    except ScraperNotFoundError as exc:
        assert "Unknown Journal" in str(exc)
    else:
        raise AssertionError("Expected ScraperNotFoundError")



def test_base_scraper_skips_single_bad_article_without_stopping():
    scraper = FailingScraper()

    items = scraper.fetch_issue(2025, "1", "1")

    assert len(items) == 1
    assert items[0]["title"] == "Valid Article"
    assert items[0]["journal_name"] == "Failing Journal"
