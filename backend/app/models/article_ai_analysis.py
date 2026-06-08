from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ArticleAIAnalysis(Base):
    __tablename__ = "article_ai_analyses"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    translated_title: Mapped[str | None] = mapped_column(Text)
    translated_abstract: Mapped[str | None] = mapped_column(Text)
    research_question: Mapped[str | None] = mapped_column(Text)
    research_method: Mapped[str | None] = mapped_column(Text)
    key_variables: Mapped[str | None] = mapped_column(Text)
    causal_relationships: Mapped[str | None] = mapped_column(Text)
    novelty_points: Mapped[str | None] = mapped_column(Text)
    overall_evaluation: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    article: Mapped["Article"] = relationship(back_populates="ai_analysis")
