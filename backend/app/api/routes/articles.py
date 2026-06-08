from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.article import (
    ArticleDeleteResponse,
    ArticleDetailResponse,
    ArticleListResponse,
    ArticleMetadataUpdateRequest,
    ArticleSaveResponse,
    ArticleTitleTranslationResponse,
)
from app.services.ai_analysis_service import (
    AIAnalysisError,
    AISettingsError,
    generate_article_ai_analysis,
    translate_article_title,
)
from app.services.article_service import (
    ArticleNotFoundError,
    delete_article,
    get_article_detail,
    list_articles,
    set_article_saved,
    update_article_metadata,
)

router = APIRouter()


@router.get("/articles", response_model=ArticleListResponse, summary="List articles")
def get_articles(
    journal: str | None = Query(default=None, description="Filter by journal names or short names, comma-separated"),
    year: int | None = Query(default=None, ge=1900, le=2100, description="Filter by publication year"),
    keyword: str | None = Query(default=None, description="Fuzzy search on title and abstract"),
    research_field: str | None = Query(default=None, description="Filter by research field"),
    saved_only: bool = Query(default=False, description="Only return saved articles"),
    has_ai_insights: bool = Query(default=False, description="Only return articles with completed AI analysis"),
    sort: str = Query(default="latest", description="Sort mode: latest or saved"),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=10, ge=1, le=50, description="Page size"),
    db: Session = Depends(get_db),
) -> ArticleListResponse:
    try:
        return list_articles(
            db,
            journal=journal,
            year=year,
            keyword=keyword,
            research_field=research_field,
            saved_only=saved_only,
            has_ai_insights=has_ai_insights,
            sort=sort,
            page=page,
            page_size=page_size,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch articles.") from exc


@router.get("/articles/{article_id}", response_model=ArticleDetailResponse, summary="Get article detail")
def get_article(article_id: int, db: Session = Depends(get_db)) -> ArticleDetailResponse:
    try:
        return get_article_detail(db, article_id)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to fetch article detail.") from exc


@router.patch("/articles/{article_id}", response_model=ArticleDetailResponse, summary="Update article metadata")
def patch_article(article_id: int, payload: ArticleMetadataUpdateRequest, db: Session = Depends(get_db)) -> ArticleDetailResponse:
    try:
        return update_article_metadata(db, article_id, payload)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to update article metadata.") from exc


@router.delete("/articles/{article_id}", response_model=ArticleDeleteResponse, summary="Delete an article")
def remove_article(article_id: int, db: Session = Depends(get_db)) -> ArticleDeleteResponse:
    try:
        return delete_article(db, article_id)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to delete article.") from exc


@router.post("/articles/{article_id}/save", response_model=ArticleSaveResponse, summary="Save an article")
def save_article(article_id: int, db: Session = Depends(get_db)) -> ArticleSaveResponse:
    try:
        return set_article_saved(db, article_id, saved=True)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to save article.") from exc


@router.delete("/articles/{article_id}/save", response_model=ArticleSaveResponse, summary="Unsave an article")
def unsave_article(article_id: int, db: Session = Depends(get_db)) -> ArticleSaveResponse:
    try:
        return set_article_saved(db, article_id, saved=False)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to update article save state.") from exc


@router.post("/articles/{article_id}/ai-analysis", response_model=ArticleDetailResponse, summary="Generate AI analysis")
def analyze_article(article_id: int, db: Session = Depends(get_db)) -> ArticleDetailResponse:
    try:
        payload = generate_article_ai_analysis(db, article_id)
        return ArticleDetailResponse(**payload)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except AISettingsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIAnalysisError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to save AI analysis.") from exc


@router.post("/articles/{article_id}/translate-title", response_model=ArticleTitleTranslationResponse, summary="Translate article title")
def translate_title_endpoint(article_id: int, db: Session = Depends(get_db)) -> ArticleTitleTranslationResponse:
    try:
        return translate_article_title(db, article_id)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Article not found.") from exc
    except AISettingsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIAnalysisError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to store translated title.") from exc
