from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.ai import AIChatRequest, AIChatResponse
from app.services.ai_analysis_service import AIAnalysisError, AISettingsError, chat_with_ai

router = APIRouter()


@router.post("/ai/chat", response_model=AIChatResponse, summary="Chat with configured AI")
def chat(payload: AIChatRequest, db: Session = Depends(get_db)) -> AIChatResponse:
    try:
        if payload.messages:
            return AIChatResponse(reply=chat_with_ai(db, payload.message, payload.messages))
        return AIChatResponse(reply=chat_with_ai(db, payload.message))
    except AISettingsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIAnalysisError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
