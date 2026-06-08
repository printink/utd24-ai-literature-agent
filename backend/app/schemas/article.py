from datetime import date, datetime

from pydantic import BaseModel, Field


class ArticleListItem(BaseModel):
    article_id: int
    title: str
    translated_title: str | None = None
    authors: str | None = None
    journal_name: str
    journal_primary_field: str | None = None
    journal_secondary_field: str | None = None
    year: int | None = None
    volume: str | None = None
    issue: str | None = None
    abstract_preview: str | None = None
    keywords: list[str] = Field(default_factory=list)
    saved: bool = False


class ArticleListResponse(BaseModel):
    items: list[ArticleListItem] = Field(default_factory=list)
    total: int
    page: int
    page_size: int


class ArticleAIAnalysisPayload(BaseModel):
    translated_title: str | None = None
    translated_abstract: str | None = None
    research_question: str | None = None
    research_method: str | None = None
    key_variables: list[str] = Field(default_factory=list)
    causal_relationships: list[str] = Field(default_factory=list)
    novelty_points: list[str] = Field(default_factory=list)
    overall_evaluation: str | None = None
    confidence: float | None = None


class ArticleDetailResponse(BaseModel):
    article_id: int
    title: str
    translated_title: str | None = None
    authors: str | None = None
    abstract: str | None = None
    article_url: str | None = None
    doi: str | None = None
    journal_name: str
    journal_primary_field: str | None = None
    journal_secondary_field: str | None = None
    year: int | None = None
    volume: str | None = None
    issue: str | None = None
    published_date: date | None = None
    keywords: list[str] = Field(default_factory=list)
    saved: bool = False
    ai_analysis: ArticleAIAnalysisPayload | None = None


class ArticleSaveResponse(BaseModel):
    article_id: int
    saved: bool
    updated_at: datetime | None = None


class ArticleMetadataUpdateRequest(BaseModel):
    abstract: str | None = None
    keywords: list[str] | None = None


class ArticleDeleteResponse(BaseModel):
    article_id: int
    deleted: bool = True


class ArticleTitleTranslationResponse(BaseModel):
    article_id: int
    translated_title: str | None = None
    analyzed_at: datetime | None = None
