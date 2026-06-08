from datetime import datetime

from pydantic import BaseModel, Field


class JournalSummary(BaseModel):
    id: int
    name: str
    short_name: str | None = None
    primary_field: str | None = None
    secondary_field: str | None = None
    source_url: str | None = None
    article_count: int = 0
    scraper_available: bool = False


class JournalListResponse(BaseModel):
    items: list[JournalSummary] = Field(default_factory=list)
    total: int


class JournalOption(BaseModel):
    value: str
    label: str


class JournalIssueOptionsResponse(BaseModel):
    journal_id: int
    journal_name: str
    short_name: str | None = None
    primary_field: str | None = None
    secondary_field: str | None = None
    years: list[int] = Field(default_factory=list)
    selected_year: int | None = None
    volumes: list[JournalOption] = Field(default_factory=list)
    selected_volume: str | None = None
    issues: list[JournalOption] = Field(default_factory=list)
    issues_by_volume: dict[str, list[JournalOption]] = Field(default_factory=dict)


class JournalCoveragePoint(BaseModel):
    year: int | None = None
    volume: str | None = None
    issue: str | None = None


class JournalCoverageItem(BaseModel):
    journal_id: int
    journal_name: str
    short_name: str | None = None
    primary_field: str | None = None
    secondary_field: str | None = None
    article_count: int = 0
    earliest_in_agent: JournalCoveragePoint = Field(default_factory=JournalCoveragePoint)
    latest_in_agent: JournalCoveragePoint = Field(default_factory=JournalCoveragePoint)
    latest_available: JournalCoveragePoint = Field(default_factory=JournalCoveragePoint)
    latest_checked_at: datetime | None = None


class JournalCoverageResponse(BaseModel):
    items: list[JournalCoverageItem] = Field(default_factory=list)
    total: int
