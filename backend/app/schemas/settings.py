from pydantic import BaseModel


class AISettingsResponse(BaseModel):
    provider: str
    base_url: str
    api_key: str
    model: str
    analysis_prompt: str


class AISettingsUpdateRequest(BaseModel):
    provider: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    analysis_prompt: str | None = None
