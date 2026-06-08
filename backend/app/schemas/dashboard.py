from pydantic import BaseModel, Field


class DashboardStat(BaseModel):
    label: str
    value: int
    note: str


class DashboardHighlight(BaseModel):
    title: str
    journal: str
    journal_primary_field: str | None = None
    journal_secondary_field: str | None = None
    year: int | None = None
    volume: str | None = None
    issue: str | None = None
    abstract_preview: str | None = None
    reason: str
    primary_href: str


class DashboardOverviewResponse(BaseModel):
    stats: list[DashboardStat] = Field(default_factory=list)
    highlight: DashboardHighlight | None = None
