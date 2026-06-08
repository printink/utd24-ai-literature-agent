from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.settings import AISettingsResponse, AISettingsUpdateRequest
from app.services.settings_service import get_ai_settings, update_ai_settings

router = APIRouter()


@router.get("/settings/ai", response_model=AISettingsResponse, summary="Get AI settings")
def get_settings(db: Session = Depends(get_db)) -> AISettingsResponse:
    try:
        settings = get_ai_settings(db)
        return AISettingsResponse(
            provider=settings.provider,
            base_url=settings.base_url,
            api_key=settings.api_key,
            model=settings.model,
            analysis_prompt=settings.analysis_prompt,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to load AI settings.") from exc


@router.put("/settings/ai", response_model=AISettingsResponse, summary="Update AI settings")
def put_settings(payload: AISettingsUpdateRequest, db: Session = Depends(get_db)) -> AISettingsResponse:
    try:
        settings = update_ai_settings(
            db,
            provider=payload.provider,
            base_url=payload.base_url,
            api_key=payload.api_key,
            model=payload.model,
            analysis_prompt=payload.analysis_prompt,
        )
        return AISettingsResponse(
            provider=settings.provider,
            base_url=settings.base_url,
            api_key=settings.api_key,
            model=settings.model,
            analysis_prompt=settings.analysis_prompt,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Failed to update AI settings.") from exc
