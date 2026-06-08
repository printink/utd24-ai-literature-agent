from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from app.services.crossref_service import CrossrefService
from app.services.openalex_service import OpenAlexService
from app.services.scrapers.base import BaseJournalScraper, ScrapedArticle, UnsupportedIssueError
from app.services.scrapers.misq import MISQScraper

logger = logging.getLogger("app.metadata.registry")


class ScraperNotFoundError(Exception):
    pass


SCRAPER_REGISTRY: dict[str, BaseJournalScraper] = {}


def register_scraper(scraper: BaseJournalScraper) -> None:
    keys = {scraper.journal_name, *scraper.aliases}
    for key in keys:
        SCRAPER_REGISTRY[key] = scraper


for scraper in (MISQScraper(),):
    register_scraper(scraper)


API_SUPPORTED_JOURNALS = {
    "The Accounting Review",
    "Journal of Accounting and Economics",
    "Journal of Accounting Research",
    "Journal of Finance",
    "Journal of Financial Economics",
    "The Review of Financial Studies",
    "Information Systems Research",
    "Informs Journal on Computing",
    "MIS Quarterly",
    "Journal of Consumer Research",
    "Journal of Marketing",
    "Journal of Marketing Research",
    "Marketing Science",
    "Management Science",
    "Operations Research",
    "Journal of Operations Management",
    "Manufacturing & Service Operations Management",
    "Production and Operations Management",
    "Academy of Management Journal",
    "Academy of Management Review",
    "Administrative Science Quarterly",
    "Organization Science",
    "Journal of International Business Studies",
    "Strategic Management Journal",
}


def get_registered_journal_names() -> set[str]:
    return {scraper.journal_name for scraper in SCRAPER_REGISTRY.values()}


def has_registered_scraper(journal_name: str | None) -> bool:
    if not journal_name:
        return False
    return journal_name in SCRAPER_REGISTRY


def can_fetch_journal(journal_name: str | None) -> bool:
    if not journal_name:
        return False
    return journal_name in API_SUPPORTED_JOURNALS or has_registered_scraper(journal_name)


def get_scraper(journal_name: str) -> BaseJournalScraper:
    scraper = SCRAPER_REGISTRY.get(journal_name)
    if scraper is None:
        raise ScraperNotFoundError(f"No scraper registered for journal: {journal_name}")
    return scraper


def resolve_volume_for_issue(scraper: BaseJournalScraper, *, year: int, volume: str | None, issue: str) -> str:
    if volume and str(volume).strip():
        return str(volume).strip()

    resolved = scraper.resolve_volume(year=year, issue=issue)
    if resolved:
        return resolved

    raise UnsupportedIssueError(
        f"Volume is required for {scraper.journal_name} year={year} issue={issue} and could not be resolved automatically."
    )


def fetch_journal_issue(
    journal_name: str,
    year: int,
    volume: str | None,
    issue: str,
    *,
    use_scraper_fallback: bool = True,
) -> list[ScrapedArticle]:
    if not can_fetch_journal(journal_name):
        raise ScraperNotFoundError(f"No fetch adapter registered for journal: {journal_name}")

    crossref_service = CrossrefService()
    openalex_service = OpenAlexService()

    source_metadata = openalex_service.lookup_source(journal_name) if journal_name in API_SUPPORTED_JOURNALS else None
    issns = _extract_issns(source_metadata)
    source_id = str((source_metadata or {}).get("id") or "").strip() or None

    merged_articles = _merge_articles(
        primary=_fetch_crossref_articles(
            crossref_service,
            journal_name=journal_name,
            issns=issns,
            year=year,
            volume=volume,
            issue=issue,
        ),
        supplemental=_fetch_openalex_articles(
            openalex_service,
            journal_name=journal_name,
            year=year,
            volume=volume,
            issue=issue,
            source_id=source_id,
        ),
    )

    _enrich_missing_fields(
        merged_articles,
        journal_name=journal_name,
        year=year,
        issns=issns,
        source_id=source_id,
        crossref_service=crossref_service,
        openalex_service=openalex_service,
    )

    if use_scraper_fallback and _needs_scraper_completion(merged_articles):
        fallback_articles = _fetch_scraper_articles(
            journal_name=journal_name,
            year=year,
            volume=volume,
            issue=issue,
        )
        if fallback_articles:
            merged_articles = _merge_articles(primary=merged_articles, supplemental=fallback_articles)

    _log_source_summary(journal_name=journal_name, articles=merged_articles)
    return [_strip_internal_fields(article) for article in merged_articles]


def _extract_issns(source_metadata: dict[str, Any] | None) -> list[str]:
    if not source_metadata:
        return []

    issns = [str(item).strip() for item in source_metadata.get("issns") or [] if str(item).strip()]
    issn_l = str(source_metadata.get("issn_l") or "").strip()
    if issn_l and issn_l not in issns:
        issns.insert(0, issn_l)
    return issns


def _fetch_crossref_articles(
    crossref_service: CrossrefService,
    *,
    journal_name: str,
    issns: list[str],
    year: int,
    volume: str | None,
    issue: str,
) -> list[dict[str, Any]]:
    if not issns:
        logger.warning("No ISSNs resolved for %s; skipping Crossref issue fetch", journal_name)
        return []
    return crossref_service.fetch_journal_issue(
        journal_name=journal_name,
        issns=issns,
        year=year,
        volume=volume,
        issue=issue,
    )


def _fetch_openalex_articles(
    openalex_service: OpenAlexService,
    *,
    journal_name: str,
    year: int,
    volume: str | None,
    issue: str,
    source_id: str | None,
) -> list[dict[str, Any]]:
    return openalex_service.fetch_journal_issue(
        journal_name=journal_name,
        year=year,
        volume=volume,
        issue=issue,
        source_id=source_id,
    )


def _fetch_scraper_articles(*, journal_name: str, year: int, volume: str | None, issue: str) -> list[dict[str, Any]]:
    if not has_registered_scraper(journal_name):
        logger.info("No scraper fallback registered for %s", journal_name)
        return []

    scraper = get_scraper(journal_name)
    resolved_volume = resolve_volume_for_issue(scraper, year=year, volume=volume, issue=issue)
    logger.info(
        "Using scraper fallback %s for journal=%s year=%s volume=%s issue=%s",
        scraper.__class__.__name__,
        journal_name,
        year,
        resolved_volume,
        issue,
    )
    return [
        dict(
            item,
            _source_trace=[f"Scraper:{scraper.__class__.__name__}"],
            _primary_source="Scraper",
        )
        for item in scraper.fetch_issue(year=year, volume=resolved_volume, issue=issue)
    ]


def _merge_articles(primary: list[dict[str, Any]], supplemental: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for article in [*primary, *supplemental]:
        article_key = _article_key(article)
        if not article_key:
            continue
        if article_key not in merged:
            merged[article_key] = dict(article)
            merged[article_key]["_source_trace"] = list(article.get("_source_trace") or [])
            order.append(article_key)
            continue
        _merge_fields(merged[article_key], article)

    return [merged[key] for key in order]


def _merge_fields(target: dict[str, Any], candidate: dict[str, Any]) -> None:
    for field in ("title", "authors", "abstract", "article_url", "doi", "year", "volume", "issue", "published_date"):
        candidate_value = candidate.get(field)
        current_value = target.get(field)
        if _should_replace(current_value, candidate_value, field=field):
            target[field] = candidate_value

    current_keywords = _normalize_keywords(target.get("keywords"))
    candidate_keywords = _normalize_keywords(candidate.get("keywords"))
    if candidate_keywords:
        target["keywords"] = _merge_keyword_lists(current_keywords, candidate_keywords)

    existing_sources = list(target.get("_source_trace") or [])
    for source in candidate.get("_source_trace") or []:
        if source not in existing_sources:
            existing_sources.append(source)
    target["_source_trace"] = existing_sources


def _should_replace(current_value: Any, candidate_value: Any, *, field: str) -> bool:
    if candidate_value in (None, "", []):
        return False
    if current_value in (None, "", []):
        return True
    if field == "abstract" and len(str(candidate_value)) > len(str(current_value)):
        return True
    if field == "article_url" and str(current_value).startswith("https://doi.org/") and not str(candidate_value).startswith("https://doi.org/"):
        return True
    return False


def _enrich_missing_fields(
    articles: list[dict[str, Any]],
    *,
    journal_name: str,
    year: int,
    issns: list[str],
    source_id: str | None,
    crossref_service: CrossrefService,
    openalex_service: OpenAlexService,
) -> None:
    for article in articles:
        doi = str(article.get("doi") or "").strip()
        title = str(article.get("title") or "").strip()

        if doi and _needs_metadata_enrichment(article):
            openalex_payload = openalex_service.fetch_work_by_doi(doi, journal_name=journal_name)
            if openalex_payload:
                _merge_fields(article, openalex_payload)

        if doi and _needs_metadata_enrichment(article):
            crossref_payload = crossref_service.fetch_work_by_doi(doi, journal_name=journal_name)
            if crossref_payload:
                _merge_fields(article, crossref_payload)

        if title and _needs_metadata_enrichment(article):
            openalex_payload = openalex_service.fetch_work_by_title(
                title,
                journal_name=journal_name,
                year=year,
                source_id=source_id,
            )
            if openalex_payload:
                _merge_fields(article, openalex_payload)

        if title and _needs_metadata_enrichment(article):
            crossref_payload = crossref_service.fetch_work_by_title(
                title,
                journal_name=journal_name,
                year=year,
                issns=issns,
            )
            if crossref_payload:
                _merge_fields(article, crossref_payload)


def _needs_metadata_enrichment(article: dict[str, Any]) -> bool:
    return not article.get("abstract") or not article.get("authors") or not _normalize_keywords(article.get("keywords"))


def _needs_scraper_completion(articles: list[dict[str, Any]]) -> bool:
    if not articles:
        return True
    return any(not article.get("title") or not article.get("article_url") or not article.get("abstract") for article in articles)


def _normalize_keywords(value: Any) -> list[str]:
    if value in (None, "", []):
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [item.strip() for item in text.split(",") if item.strip()]


def _merge_keyword_lists(current: list[str], incoming: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for keyword in [*current, *incoming]:
        lowered = keyword.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        merged.append(keyword)
    return merged


def _article_key(payload: dict[str, Any]) -> str:
    doi = str(payload.get("doi") or "").strip().lower()
    if doi:
        return f"doi:{doi}"
    article_url = str(payload.get("article_url") or "").strip().lower()
    if article_url:
        return f"url:{article_url}"
    title = str(payload.get("title") or "").strip().lower()
    year = str(payload.get("year") or "")
    return f"title:{title}|year:{year}" if title else ""


def _strip_internal_fields(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if not str(key).startswith("_")
    }


def _log_source_summary(*, journal_name: str, articles: list[dict[str, Any]]) -> None:
    if not articles:
        logger.info("No articles aggregated for %s", journal_name)
        return

    primary_sources = Counter(str(article.get("_primary_source") or "Unknown") for article in articles)
    logger.info("Aggregated %s articles for %s with source ratio=%s", len(articles), journal_name, dict(primary_sources))
    for article in articles:
        logger.info(
            "Article source trace title=%s sources=%s",
            article.get("title", ""),
            article.get("_source_trace") or [],
        )
