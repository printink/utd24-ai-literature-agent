from __future__ import annotations

import json
import logging
from datetime import date, datetime

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.models import Article, Journal
from app.services.scrapers.base import ScrapedArticle

logger = logging.getLogger("app.update.article_ingest")
FRONT_MATTER_TITLES = {
    "editorial board",
    "focus on authors",
    "from the editor",
    "table of contents",
    "masthead",
}


class JournalNotFoundError(Exception):
    pass


class InvalidArticlePayloadError(Exception):
    pass


def parse_published_date(value: str) -> date | None:
    cleaned = value.strip()
    if not cleaned:
        return None

    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue

    return None


def normalize_keywords(value: object) -> list[str]:
    if value in (None, "", []):
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass
        return [item.strip() for item in text.split(",") if item.strip()]
    return []


def serialize_keywords(keywords: list[str]) -> str | None:
    unique_keywords: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        normalized = keyword.strip()
        lowered = normalized.casefold()
        if normalized and lowered not in seen:
            unique_keywords.append(normalized)
            seen.add(lowered)
    return json.dumps(unique_keywords, ensure_ascii=False) if unique_keywords else None


def merge_keywords(existing: object, incoming: object) -> str | None:
    merged: list[str] = []
    seen: set[str] = set()
    for keyword in [*normalize_keywords(existing), *normalize_keywords(incoming)]:
        lowered = keyword.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        merged.append(keyword)
    return serialize_keywords(merged)


def find_journal(session: Session, journal_name: str) -> Journal | None:
    term = journal_name.strip()
    if not term:
        return None

    return session.scalar(select(Journal).where(or_(Journal.name == term, Journal.short_name == term)))


def get_existing_article(session: Session, journal_id: int, payload: ScrapedArticle) -> Article | None:
    doi = payload.get("doi", "").strip()
    if doi:
        existing = session.scalar(select(Article).where(Article.doi == doi))
        if existing is not None:
            return existing

    article_url = payload.get("article_url", "").strip()
    if article_url:
        existing = session.scalar(
            select(Article).where(
                Article.journal_id == journal_id,
                Article.article_url == article_url,
            )
        )
        if existing is not None:
            return existing

    return None


def build_article_model(journal_id: int, payload: ScrapedArticle) -> Article:
    title = payload.get("title", "").strip()
    if not title:
        raise InvalidArticlePayloadError("Article title is required")

    return Article(
        journal_id=journal_id,
        title=title,
        authors=payload.get("authors", "").strip() or None,
        abstract=payload.get("abstract", "").strip() or None,
        article_url=payload.get("article_url", "").strip() or None,
        doi=payload.get("doi", "").strip() or None,
        keywords=serialize_keywords(normalize_keywords(payload.get("keywords"))),
        year=payload.get("year"),
        volume=payload.get("volume", "").strip() or None,
        issue=payload.get("issue", "").strip() or None,
        published_date=parse_published_date(payload.get("published_date", "")),
    )


def sync_existing_article(article: Article, payload: ScrapedArticle) -> bool:
    published_date = parse_published_date(payload.get("published_date", ""))
    source_keywords = serialize_keywords(normalize_keywords(payload.get("keywords")))
    field_updates = {
        "title": payload.get("title", "").strip() or article.title,
        "authors": payload.get("authors", "").strip() or article.authors,
        "abstract": payload.get("abstract", "").strip() or article.abstract,
        "article_url": payload.get("article_url", "").strip() or article.article_url,
        "doi": payload.get("doi", "").strip() or article.doi,
        "keywords": source_keywords,
        "year": payload.get("year") or article.year,
        "volume": payload.get("volume", "").strip() or article.volume,
        "issue": payload.get("issue", "").strip() or article.issue,
        "published_date": published_date or article.published_date,
    }

    changed = False
    for field, value in field_updates.items():
        if getattr(article, field) != value:
            setattr(article, field, value)
            changed = True

    return changed


def purge_front_matter_articles(session: Session, journal_id: int, articles_list: list[ScrapedArticle]) -> int:
    targets = {
        (
            item.get("year"),
            str(item.get("volume") or "").strip() or None,
            str(item.get("issue") or "").strip() or None,
        )
        for item in articles_list
    }
    deleted = 0
    for year, volume, issue in targets:
        conditions = [
            Article.journal_id == journal_id,
            func.lower(Article.title).in_(FRONT_MATTER_TITLES),
        ]
        if year is not None:
            conditions.append(Article.year == year)
        if volume is not None:
            conditions.append(Article.volume == volume)
        if issue is not None:
            conditions.append(Article.issue == issue)
        result = session.execute(delete(Article).where(*conditions))
        deleted += int(result.rowcount or 0)
    return deleted


def delete_journal_articles(
    session: Session,
    journal_name: str,
    *,
    year: int | None = None,
    volume: str | None = None,
    issue: str | None = None,
) -> int:
    journal = find_journal(session, journal_name)
    if journal is None:
        raise JournalNotFoundError(f"Journal not found: {journal_name}")

    statement = select(Article).where(Article.journal_id == journal.id)
    if year is not None:
        statement = statement.where(Article.year == year)
    if volume is not None:
        statement = statement.where(Article.volume == str(volume).strip())
    if issue is not None:
        statement = statement.where(Article.issue == str(issue).strip())

    articles = session.scalars(statement).all()
    deleted = len(articles)
    for article in articles:
        session.delete(article)
    session.commit()
    logger.info(
        "Deleted articles for %s with year=%s volume=%s issue=%s deleted=%s",
        journal.name,
        year,
        volume,
        issue,
        deleted,
    )
    return deleted


def save_articles(session: Session, journal_name: str, articles_list: list[ScrapedArticle]) -> tuple[int, int, int]:
    journal = find_journal(session, journal_name)
    if journal is None:
        raise JournalNotFoundError(f"Journal not found: {journal_name}")

    deleted_front_matter = purge_front_matter_articles(session, journal.id, articles_list)
    inserted = 0
    updated = 0
    skipped = 0

    for item in articles_list:
        try:
            existing = get_existing_article(session, journal.id, item)
            if existing is not None:
                if sync_existing_article(existing, item):
                    updated += 1
                else:
                    skipped += 1
                continue

            with session.begin_nested():
                session.add(build_article_model(journal.id, item))
                session.flush()
            inserted += 1
        except Exception:
            skipped += 1
            logger.exception(
                "Failed to save scraped article for journal=%s title=%s",
                journal.name,
                item.get("title", ""),
            )

    session.commit()
    logger.info(
        "Saved scraped articles for %s with inserted=%s updated=%s skipped=%s deleted_front_matter=%s",
        journal.name,
        inserted,
        updated,
        skipped,
        deleted_front_matter,
    )
    return inserted, updated, skipped
