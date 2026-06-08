from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Journal(Base):
    __tablename__ = "journals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(100), unique=True)
    primary_field: Mapped[str | None] = mapped_column(String(255))
    secondary_field: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(Text)
    remote_latest_year: Mapped[int | None] = mapped_column(Integer)
    remote_latest_volume: Mapped[str | None] = mapped_column(String(100))
    remote_latest_issue: Mapped[str | None] = mapped_column(String(100))
    remote_latest_checked_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    articles: Mapped[list["Article"]] = relationship(
        back_populates="journal",
        cascade="all, delete-orphan",
    )
