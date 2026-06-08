from pydantic import BaseModel, Field


class JournalUpdateRequest(BaseModel):
    journal_name: str
    year: int = Field(ge=1900, le=2100)
    issue: int = Field(ge=1)
    volume: str | None = None


class JournalUpdateResponse(BaseModel):
    journal_name: str
    total_fetched: int
    new_inserted: int
    updated: int = 0
    skipped: int


class JournalClearRequest(BaseModel):
    journal_name: str
    year: int | None = Field(default=None, ge=1900, le=2100)
    volume: str | None = None
    issue: int | None = Field(default=None, ge=1)


class JournalClearResponse(BaseModel):
    journal_name: str
    deleted: int
    year: int | None = None
    volume: str | None = None
    issue: int | None = None
