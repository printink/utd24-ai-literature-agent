from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, outerjoin, select
from sqlalchemy.orm import Session, joinedload

from app.models import Article, ArticleAIAnalysis, Journal
from app.schemas.article import (
    ArticleAIAnalysisPayload,
    ArticleDeleteResponse,
    ArticleDetailResponse,
    ArticleListItem,
    ArticleListResponse,
    ArticleMetadataUpdateRequest,
    ArticleSaveResponse,
)
from app.services.update_service import normalize_keywords, serialize_keywords

ABSTRACT_PREVIEW_LIMIT = 240
ALLOWED_SORTS = {"latest", "saved"}


class ArticleNotFoundError(Exception):
    pass


def parse_list_field(value: object) -> list[str]:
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


def parse_keywords(value: object) -> list[str]:
    return parse_list_field(value)


def parse_journal_filters(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def build_abstract_preview(abstract: str | None) -> str | None:
    if not abstract:
        return None

    normalized = " ".join(abstract.split())
    if len(normalized) <= ABSTRACT_PREVIEW_LIMIT:
        return normalized
    return f"{normalized[:ABSTRACT_PREVIEW_LIMIT].rstrip()}..."


def build_ai_analysis_payload(ai_analysis: ArticleAIAnalysis | None) -> ArticleAIAnalysisPayload | None:
    if ai_analysis is None:
        return None

    return ArticleAIAnalysisPayload(
        translated_title=ai_analysis.translated_title,
        translated_abstract=ai_analysis.translated_abstract,
        research_question=ai_analysis.research_question,
        research_method=ai_analysis.research_method,
        key_variables=parse_list_field(ai_analysis.key_variables),
        causal_relationships=parse_list_field(ai_analysis.causal_relationships),
        novelty_points=parse_list_field(ai_analysis.novelty_points),
        overall_evaluation=ai_analysis.overall_evaluation,
        confidence=ai_analysis.confidence,
    )


def _build_article_query(
    *,
    journal: str | None = None,
    year: int | None = None,
    keyword: str | None = None,
    research_field: str | None = None,
    saved_only: bool = False,
    has_ai_insights: bool = False,
):
    query = (
        select(
            Article,
            Journal.name.label("journal_name"),
            Journal.primary_field.label("journal_primary_field"),
            Journal.secondary_field.label("journal_secondary_field"),
            ArticleAIAnalysis.translated_title.label("translated_title"),
        )
        .select_from(outerjoin(Article, ArticleAIAnalysis, Article.id == ArticleAIAnalysis.article_id))
        .join(Journal, Article.journal_id == Journal.id)
    )

    journal_terms = parse_journal_filters(journal)
    if journal_terms:
        journal_conditions = [
            or_(Journal.name.ilike(term), Journal.short_name.ilike(term))
            for raw_term in journal_terms
            for term in [raw_term if any(token in raw_term for token in ("%", "_")) else f"%{raw_term}%"]
        ]
        query = query.where(or_(*journal_conditions))

    if year is not None:
        query = query.where(Article.year == year)

    if keyword:
        keyword_term = keyword.strip()
        if keyword_term:
            query = query.where(
                or_(Article.title.ilike(f"%{keyword_term}%"), Article.abstract.ilike(f"%{keyword_term}%"))
            )

    if research_field:
        field_term = research_field.strip()
        if field_term:
            query = query.where(
                or_(Journal.primary_field == field_term, Journal.secondary_field == field_term)
            )

    if saved_only:
        query = query.where(Article.saved.is_(True))

    if has_ai_insights:
        query = query.where(ArticleAIAnalysis.id.is_not(None))

    return query


def _build_order_by(sort: str):
    normalized_sort = sort if sort in ALLOWED_SORTS else "latest"
    if normalized_sort == "saved":
        return [Article.saved.desc(), Article.updated_at.desc(), Article.year.desc(), Article.published_date.desc(), Article.id.desc()]
    return [Article.year.desc(), Article.published_date.desc(), Article.id.desc()]


def list_articles(
    db: Session,
    *,
    journal: str | None = None,
    year: int | None = None,
    keyword: str | None = None,
    research_field: str | None = None,
    saved_only: bool = False,
    has_ai_insights: bool = False,
    sort: str = "latest",
    page: int = 1,
    page_size: int = 10,
) -> ArticleListResponse:
    query = _build_article_query(
        journal=journal,
        year=year,
        keyword=keyword,
        research_field=research_field,
        saved_only=saved_only,
        has_ai_insights=has_ai_insights,
    )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = (
        db.execute(
            query.order_by(*_build_order_by(sort))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .all()
    )

    items = [
        ArticleListItem(
            article_id=article.id,
            title=article.title,
            translated_title=translated_title,
            authors=article.authors,
            journal_name=journal_name,
            journal_primary_field=journal_primary_field,
            journal_secondary_field=journal_secondary_field,
            year=article.year,
            volume=article.volume,
            issue=article.issue,
            abstract_preview=build_abstract_preview(article.abstract),
            keywords=parse_keywords(article.keywords),
            saved=article.saved,
        )
        for article, journal_name, journal_primary_field, journal_secondary_field, translated_title in rows
    ]

    return ArticleListResponse(items=items, total=total, page=page, page_size=page_size)


def get_article_detail(db: Session, article_id: int) -> ArticleDetailResponse:
    article = db.scalar(
        select(Article)
        .options(joinedload(Article.journal), joinedload(Article.ai_analysis))
        .where(Article.id == article_id)
    )

    if article is None:
        raise ArticleNotFoundError(f"Article {article_id} not found")

    return ArticleDetailResponse(
        article_id=article.id,
        title=article.title,
        translated_title=article.ai_analysis.translated_title if article.ai_analysis else None,
        authors=article.authors,
        abstract=article.abstract,
        article_url=article.article_url,
        doi=article.doi,
        journal_name=article.journal.name,
        journal_primary_field=article.journal.primary_field,
        journal_secondary_field=article.journal.secondary_field,
        year=article.year,
        volume=article.volume,
        issue=article.issue,
        published_date=article.published_date,
        keywords=parse_keywords(article.keywords),
        saved=article.saved,
        ai_analysis=build_ai_analysis_payload(article.ai_analysis),
    )


def set_article_saved(db: Session, article_id: int, *, saved: bool) -> ArticleSaveResponse:
    article = db.scalar(select(Article).where(Article.id == article_id))
    if article is None:
        raise ArticleNotFoundError(f"Article {article_id} not found")

    article.saved = saved
    db.commit()
    db.refresh(article)
    return ArticleSaveResponse(article_id=article.id, saved=article.saved, updated_at=article.updated_at)


def update_article_metadata(db: Session, article_id: int, payload: ArticleMetadataUpdateRequest) -> ArticleDetailResponse:
    article = db.scalar(select(Article).where(Article.id == article_id))
    if article is None:
        raise ArticleNotFoundError(f"Article {article_id} not found")

    article.abstract = payload.abstract.strip() or None if payload.abstract is not None else article.abstract
    article.keywords = serialize_keywords(normalize_keywords(payload.keywords)) if payload.keywords is not None else article.keywords

    db.commit()
    return get_article_detail(db, article_id)


def delete_article(db: Session, article_id: int) -> ArticleDeleteResponse:
    article = db.scalar(select(Article).where(Article.id == article_id))
    if article is None:
        raise ArticleNotFoundError(f"Article {article_id} not found")

    db.delete(article)
    db.commit()
    return ArticleDeleteResponse(article_id=article_id, deleted=True)


def get_library_stats(db: Session) -> dict[str, int]:
    journals_tracked = db.scalar(select(func.count()).select_from(Journal)) or 0
    papers_in_library = db.scalar(select(func.count()).select_from(Article)) or 0
    week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    new_this_week = db.scalar(select(func.count()).select_from(Article).where(Article.created_at >= week_ago)) or 0
    ai_analyses_generated = db.scalar(select(func.count()).select_from(ArticleAIAnalysis)) or 0
    saved_papers = db.scalar(select(func.count()).select_from(Article).where(Article.saved.is_(True))) or 0
    return {
        "journals_tracked": int(journals_tracked),
        "papers_in_library": int(papers_in_library),
        "new_this_week": int(new_this_week),
        "ai_analyses_generated": int(ai_analyses_generated),
        "saved_papers": int(saved_papers),
    }
