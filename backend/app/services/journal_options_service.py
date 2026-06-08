from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session

from app.models import Article, Journal
from app.schemas.journal import (
    JournalCoverageItem,
    JournalCoveragePoint,
    JournalCoverageResponse,
    JournalIssueOptionsResponse,
    JournalOption,
)
from app.services.crossref_service import CrossrefService
from app.services.openalex_service import OpenAlexService
from app.services.scrapers import can_fetch_journal


class JournalOptionsNotFoundError(Exception):
    pass


class JournalOptionsUnavailableError(Exception):
    pass


MAX_REMOTE_YEAR_SCAN = 5


def get_journal_issue_options(
    session: Session,
    *,
    journal_id: int,
    year: int | None = None,
) -> JournalIssueOptionsResponse:
    journal = _get_journal_or_raise(session, journal_id)
    _ensure_journal_fetchable(journal)

    openalex_service = OpenAlexService()
    crossref_service = CrossrefService()

    source_metadata = openalex_service.lookup_source(journal.name)
    source_id = str((source_metadata or {}).get("id") or "").strip() or None
    issns = _extract_issns(source_metadata)

    years = _collect_years(session, journal_id=journal.id, source_metadata=source_metadata)
    selected_year = _resolve_selected_year(year, years)

    catalog = _build_issue_catalog(
        api_articles=_fetch_api_year_articles(
            journal_name=journal.name,
            selected_year=selected_year,
            source_id=source_id,
            issns=issns,
            openalex_service=openalex_service,
            crossref_service=crossref_service,
        ),
        db_articles=_fetch_db_year_articles(session, journal_id=journal.id, selected_year=selected_year),
    )

    volumes = [JournalOption(value=value, label=f"Volume {value}") for value in _sort_tokens(catalog.keys(), reverse=True)]
    selected_volume = volumes[0].value if volumes else None
    issues_by_volume = {
        volume: [JournalOption(value=issue, label=f"Issue {issue}") for issue in _sort_tokens(issues, reverse=False)]
        for volume, issues in catalog.items()
    }
    issues = list(issues_by_volume.get(selected_volume or "", []))

    return JournalIssueOptionsResponse(
        journal_id=journal.id,
        journal_name=journal.name,
        short_name=journal.short_name,
        primary_field=journal.primary_field,
        secondary_field=journal.secondary_field,
        years=years,
        selected_year=selected_year,
        volumes=volumes,
        selected_volume=selected_volume,
        issues=issues,
        issues_by_volume=issues_by_volume,
    )



def list_journal_coverage(session: Session) -> JournalCoverageResponse:
    journals = session.scalars(select(Journal).order_by(Journal.primary_field.asc().nulls_last(), Journal.name.asc())).all()
    items = [_build_coverage_item(session, journal) for journal in journals]
    return JournalCoverageResponse(items=items, total=len(items))



def refresh_journal_coverage(session: Session, *, journal_id: int) -> JournalCoverageItem:
    journal = _get_journal_or_raise(session, journal_id)
    _ensure_journal_fetchable(journal)

    latest_point = _fetch_remote_latest_point(journal)
    journal.remote_latest_year = latest_point.year
    journal.remote_latest_volume = latest_point.volume
    journal.remote_latest_issue = latest_point.issue
    journal.remote_latest_checked_at = datetime.utcnow()
    session.commit()
    session.refresh(journal)
    return _build_coverage_item(session, journal)



def _build_coverage_item(session: Session, journal: Journal) -> JournalCoverageItem:
    earliest = session.execute(
        select(Article.year, Article.volume, Article.issue)
        .where(Article.journal_id == journal.id)
        .order_by(asc(Article.year), asc(Article.published_date), asc(Article.id))
        .limit(1)
    ).first()
    latest = session.execute(
        select(Article.year, Article.volume, Article.issue)
        .where(Article.journal_id == journal.id)
        .order_by(desc(Article.year), desc(Article.published_date), desc(Article.id))
        .limit(1)
    ).first()
    article_count = session.scalar(select(func.count()).select_from(Article).where(Article.journal_id == journal.id)) or 0

    return JournalCoverageItem(
        journal_id=journal.id,
        journal_name=journal.name,
        short_name=journal.short_name,
        primary_field=journal.primary_field,
        secondary_field=journal.secondary_field,
        article_count=int(article_count),
        earliest_in_agent=_row_to_point(earliest),
        latest_in_agent=_row_to_point(latest),
        latest_available=JournalCoveragePoint(
            year=journal.remote_latest_year,
            volume=journal.remote_latest_volume,
            issue=journal.remote_latest_issue,
        ),
        latest_checked_at=journal.remote_latest_checked_at,
    )



def _fetch_remote_latest_point(journal: Journal) -> JournalCoveragePoint:
    openalex_service = OpenAlexService()
    crossref_service = CrossrefService()
    source_metadata = openalex_service.lookup_source(journal.name)
    source_id = str((source_metadata or {}).get("id") or "").strip() or None
    issns = _extract_issns(source_metadata)
    years = _collect_years_from_source(source_metadata)

    for year in years[:MAX_REMOTE_YEAR_SCAN]:
        catalog = _build_issue_catalog(
            api_articles=_fetch_api_year_articles(
                journal_name=journal.name,
                selected_year=year,
                source_id=source_id,
                issns=issns,
                openalex_service=openalex_service,
                crossref_service=crossref_service,
            ),
            db_articles=[],
        )
        if not catalog:
            continue
        latest_volume = _sort_tokens(catalog.keys(), reverse=True)[0]
        latest_issue = _sort_tokens(catalog.get(latest_volume, []), reverse=True)[0]
        return JournalCoveragePoint(year=year, volume=latest_volume, issue=latest_issue)

    return JournalCoveragePoint()



def _get_journal_or_raise(session: Session, journal_id: int) -> Journal:
    journal = session.scalar(select(Journal).where(Journal.id == journal_id))
    if journal is None:
        raise JournalOptionsNotFoundError(f"Journal {journal_id} not found")
    return journal



def _ensure_journal_fetchable(journal: Journal) -> None:
    if not can_fetch_journal(journal.name):
        raise JournalOptionsUnavailableError(f"No fetch adapter registered for journal: {journal.name}")



def _extract_issns(source_metadata: dict[str, Any] | None) -> list[str]:
    if not source_metadata:
        return []
    issns = [str(item).strip() for item in source_metadata.get("issns") or [] if str(item).strip()]
    issn_l = str(source_metadata.get("issn_l") or "").strip()
    if issn_l and issn_l not in issns:
        issns.insert(0, issn_l)
    return issns



def _collect_years(session: Session, *, journal_id: int, source_metadata: dict[str, Any] | None) -> list[int]:
    years = set(_collect_years_from_source(source_metadata))
    db_years = session.scalars(select(Article.year).where(Article.journal_id == journal_id, Article.year.is_not(None))).all()
    years.update(int(item) for item in db_years if item)
    return sorted(years, reverse=True)



def _collect_years_from_source(source_metadata: dict[str, Any] | None) -> list[int]:
    years = {
        int(count_item["year"])
        for count_item in (source_metadata or {}).get("counts_by_year") or []
        if int(count_item.get("works_count") or 0) > 0 and int(count_item.get("year") or 0) > 0
    }
    return sorted(years, reverse=True)



def _resolve_selected_year(requested_year: int | None, years: list[int]) -> int | None:
    if requested_year is not None:
        return requested_year
    if years:
        return years[0]
    return None



def _fetch_api_year_articles(
    *,
    journal_name: str,
    selected_year: int | None,
    source_id: str | None,
    issns: list[str],
    openalex_service: OpenAlexService,
    crossref_service: CrossrefService,
) -> list[dict[str, Any]]:
    if selected_year is None:
        return []
    crossref_articles = crossref_service.fetch_journal_year(
        journal_name=journal_name,
        issns=issns,
        year=selected_year,
    ) if issns else []
    openalex_articles = openalex_service.fetch_journal_year(
        journal_name=journal_name,
        year=selected_year,
        source_id=source_id,
    )
    return _merge_articles(crossref_articles, openalex_articles)



def _fetch_db_year_articles(session: Session, *, journal_id: int, selected_year: int | None) -> list[dict[str, Any]]:
    if selected_year is None:
        return []
    rows = session.execute(
        select(Article.volume, Article.issue)
        .where(
            Article.journal_id == journal_id,
            Article.year == selected_year,
            Article.volume.is_not(None),
            Article.issue.is_not(None),
        )
    ).all()
    return [
        {"volume": str(volume).strip(), "issue": str(issue).strip()}
        for volume, issue in rows
        if str(volume or "").strip() and str(issue or "").strip()
    ]



def _build_issue_catalog(*, api_articles: list[dict[str, Any]], db_articles: list[dict[str, Any]]) -> dict[str, list[str]]:
    catalog: dict[str, set[str]] = defaultdict(set)
    for article in [*api_articles, *db_articles]:
        volume = str(article.get("volume") or "").strip()
        issue = str(article.get("issue") or "").strip()
        if not volume or not issue:
            continue
        catalog[volume].add(issue)
    return {volume: list(issues) for volume, issues in catalog.items()}



def _merge_articles(primary: list[dict[str, Any]], supplemental: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for article in [*primary, *supplemental]:
        key = _article_key(article)
        if not key:
            continue
        if key not in merged:
            merged[key] = dict(article)
            continue
        if not merged[key].get("volume") and article.get("volume"):
            merged[key]["volume"] = article.get("volume")
        if not merged[key].get("issue") and article.get("issue"):
            merged[key]["issue"] = article.get("issue")
    return list(merged.values())



def _article_key(article: dict[str, Any]) -> str:
    doi = str(article.get("doi") or "").strip().lower()
    if doi:
        return f"doi:{doi}"
    title = str(article.get("title") or "").strip().lower()
    year = str(article.get("year") or "")
    return f"title:{title}|year:{year}" if title else ""



def _sort_tokens(tokens: Any, *, reverse: bool) -> list[str]:
    def sort_key(value: str) -> tuple[int, str]:
        text = str(value).strip()
        return (0, f"{int(text):08d}") if text.isdigit() else (1, text.casefold())

    return [
        str(token)
        for token in sorted({str(token).strip() for token in tokens if str(token).strip()}, key=sort_key, reverse=reverse)
    ]



def _row_to_point(row: Any) -> JournalCoveragePoint:
    if not row:
        return JournalCoveragePoint()
    return JournalCoveragePoint(year=row[0], volume=row[1], issue=row[2])
