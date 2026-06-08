from datetime import date

from pydantic import BaseModel

from app.schemas.article import ArticleDetailResponse


class DailyPickResponse(BaseModel):
    date: date
    article: ArticleDetailResponse | None = None
    reason: str | None = None
    analysis_ready: bool = False
    analysis_message: str | None = None
