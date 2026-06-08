from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Article, Journal
from app.services.crossref_service import CrossrefService
from app.services.openalex_service import OpenAlexService
from app.services.update_service import normalize_keywords, serialize_keywords

logger = logging.getLogger("app.refresh.article_metadata")


def refresh_all_article_metadata(session: Session) -> dict[str, int]:
    crossref_service = CrossrefService()
    openalex_service = OpenAlexService()
    source_cache: dict[int, dict[str, Any]] = {}

    total = 0
    updated = 0
    refreshed_abstract = 0
    refreshed_keywords = 0

    articles = session.scalars(
        select(Article)
        .options(joinedload(Article.journal))
        .order_by(Article.id.asc())
    ).all()

    for article in articles:
        total += 1
        journal = article.journal
        if journal is None:
            continue

        source_metadata = source_cache.get(journal.id)
        if source_metadata is None:
            source_metadata = openalex_service.lookup_source(journal.name) or {}
            source_cache[journal.id] = source_metadata

        source_id = str(source_metadata.get("id") or "").strip() or None
        issns = _extract_issns(source_metadata)

        candidates: list[dict[str, Any]] = []
        doi = str(article.doi or "").strip()
        title = str(article.title or "").strip()

        if doi:
            openalex_payload = openalex_service.fetch_work_by_doi(doi, journal_name=journal.name)
            if openalex_payload:
                candidates.append(openalex_payload)
            crossref_payload = crossref_service.fetch_work_by_doi(doi, journal_name=journal.name)
            if crossref_payload:
                candidates.append(crossref_payload)

        needs_title_lookup = not _best_abstract(candidates) or not _best_keywords(candidates)
        if title and needs_title_lookup:
            openalex_payload = openalex_service.fetch_work_by_title(
                title,
                journal_name=journal.name,
                year=article.year,
                source_id=source_id,
            )
            if openalex_payload:
                candidates.append(openalex_payload)
            crossref_payload = crossref_service.fetch_work_by_title(
                title,
                journal_name=journal.name,
                year=article.year,
                issns=issns,
            )
            if crossref_payload:
                candidates.append(crossref_payload)

        changed = False

        best_abstract = _best_abstract(candidates)
        if best_abstract and best_abstract != (article.abstract or ""):
            article.abstract = best_abstract
            refreshed_abstract += 1
            changed = True

        best_keywords = _best_keywords(candidates)
        serialized_keywords = serialize_keywords(best_keywords)
        if article.keywords != serialized_keywords:
            article.keywords = serialized_keywords
            refreshed_keywords += 1
            changed = True

        best_authors = _first_non_empty(candidates, "authors")
        if best_authors and best_authors != (article.authors or ""):
            article.authors = best_authors
            changed = True

        best_url = _best_article_url(candidates)
        if best_url and best_url != (article.article_url or ""):
            article.article_url = best_url
            changed = True

        if changed:
            updated += 1

    session.commit()
    logger.info(
        "Refreshed article metadata with total=%s updated=%s refreshed_abstract=%s refreshed_keywords=%s",
        total,
        updated,
        refreshed_abstract,
        refreshed_keywords,
    )
    return {
        "total": total,
        "updated": updated,
        "refreshed_abstract": refreshed_abstract,
        "refreshed_keywords": refreshed_keywords,
    }


def _extract_issns(source_metadata: dict[str, Any] | None) -> list[str]:
    if not source_metadata:
        return []
    issns = [str(item).strip() for item in source_metadata.get("issns") or [] if str(item).strip()]
    issn_l = str(source_metadata.get("issn_l") or "").strip()
    if issn_l and issn_l not in issns:
        issns.insert(0, issn_l)
    return issns


def _best_abstract(candidates: list[dict[str, Any]]) -> str:
    abstracts = [str(item.get("abstract") or "").strip() for item in candidates if str(item.get("abstract") or "").strip()]
    if not abstracts:
        return ""
    return max(abstracts, key=len)


def _best_keywords(candidates: list[dict[str, Any]]) -> list[str]:
    for item in candidates:
        keywords = normalize_keywords(item.get("keywords"))
        if keywords:
            return keywords
    return []


def _first_non_empty(candidates: list[dict[str, Any]], field: str) -> str:
    for item in candidates:
        value = str(item.get(field) or "").strip()
        if value:
            return value
    return ""


def _best_article_url(candidates: list[dict[str, Any]]) -> str:
    preferred: list[str] = []
    fallback: list[str] = []
    for item in candidates:
        url = str(item.get("article_url") or "").strip()
        if not url:
            continue
        if url.startswith("https://doi.org/"):
            fallback.append(url)
        else:
            preferred.append(url)
    return preferred[0] if preferred else (fallback[0] if fallback else "")
