from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Article, ArticleAIAnalysis
from app.schemas.ai import AIChatMessage
from app.schemas.article import ArticleTitleTranslationResponse
from app.services.article_service import ArticleNotFoundError, get_article_detail
from app.services.settings_service import AISettingsData, get_ai_settings


class AISettingsError(Exception):
    pass


class AIAnalysisError(Exception):
    pass


TITLE_TRANSLATION_PROMPT = (
    "你是学术论文标题翻译助手。请只输出 JSON，不要附加解释。"
    "JSON 字段必须包含 translated_title，使用简体中文，忠于原标题，不要添加不存在的信息。"
)

CHAT_SYSTEM_PROMPT = (
    "你是 UTD24 Daily 本地研究工作台中的研究助理。"
    "请用简体中文回答，语气专业、简洁、可执行。"
    "如果用户提到论文阅读、研究设计、变量关系、方法比较或文献梳理，请优先从管理学与信息系统研究视角回答。"
)

CHAT_CONTINUE_PROMPT = "请从上一句未完成的地方继续输出，不要重复已经给出的内容，并保留原有 Markdown 与 LaTeX 格式。"
CHAT_MAX_CONTINUATIONS = 3


class AIAnalysisService:
    def __init__(self, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def generate_analysis(self, db: Session, article_id: int) -> Article:
        article = _get_article(db, article_id)
        settings = get_ai_settings(db)
        _validate_settings(settings)

        content = self._request_completion_content(
            settings=settings,
            messages=[
                {"role": "system", "content": settings.analysis_prompt},
                {"role": "user", "content": _build_analysis_user_prompt(article)},
            ],
            expect_json=True,
        )
        payload = _parse_json_content(content)
        if not isinstance(payload, dict):
            raise AIAnalysisError("AI response payload is not an object.")
        normalized = _normalize_analysis_payload(payload)
        _save_analysis(db, article, normalized)
        return article

    def translate_title(self, db: Session, article_id: int) -> ArticleTitleTranslationResponse:
        article = _get_article(db, article_id)
        settings = get_ai_settings(db)
        _validate_settings(settings)

        content = self._request_completion_content(
            settings=settings,
            messages=[
                {"role": "system", "content": TITLE_TRANSLATION_PROMPT},
                {"role": "user", "content": _build_title_translation_prompt(article)},
            ],
            expect_json=True,
        )
        payload = _parse_json_content(content)
        translated_title = str(payload.get("translated_title") or "").strip()
        if not translated_title:
            raise AIAnalysisError("AI returned an empty translated title.")

        analysis = article.ai_analysis
        if analysis is None:
            analysis = ArticleAIAnalysis(article_id=article.id)
            db.add(analysis)
            article.ai_analysis = analysis

        analysis.translated_title = translated_title
        analysis.analyzed_at = datetime.utcnow()
        db.commit()
        db.refresh(analysis)

        return ArticleTitleTranslationResponse(
            article_id=article.id,
            translated_title=analysis.translated_title,
            analyzed_at=analysis.analyzed_at,
        )

    def chat(self, db: Session, message: str, messages: list[AIChatMessage] | None = None) -> str:
        settings = get_ai_settings(db)
        _validate_settings(settings)
        cleaned_message = str(message).strip()
        if not cleaned_message:
            raise AIAnalysisError("Chat message cannot be empty.")

        history = _normalize_chat_history(messages or [])
        if not history or history[-1] != {"role": "user", "content": cleaned_message}:
            history.append({"role": "user", "content": cleaned_message})

        return self._request_completion_content(
            settings=settings,
            messages=[{"role": "system", "content": CHAT_SYSTEM_PROMPT}, *history],
            expect_json=False,
        )

    def _request_completion_content(
        self,
        *,
        settings: AISettingsData,
        messages: list[dict[str, str]],
        expect_json: bool,
    ) -> str:
        url = _build_chat_completion_url(settings.base_url)
        headers = {
            "Authorization": f"Bearer {settings.api_key.strip()}",
            "Accept": "application/json",
        }
        base_body = {
            "model": settings.model,
            "temperature": 0.2,
            "max_tokens": 900 if expect_json else 1400,
            "stream": False,
            "messages": messages,
        }

        attempts = [(True, 180), (False, 300)] if expect_json else [(False, 240)]
        model_candidates = _build_model_candidates(settings.model)
        last_error: str | None = None

        for model_name in model_candidates:
            for use_response_format, timeout_seconds in attempts:
                body = dict(base_body)
                body["model"] = model_name
                if use_response_format:
                    body["response_format"] = {"type": "json_object"}

                try:
                    content = self._post_and_collect_content(
                        url=url,
                        headers=headers,
                        body=body,
                        timeout_seconds=timeout_seconds,
                        expect_json=expect_json,
                    )
                except requests.ReadTimeout:
                    last_error = f"AI request timed out after {timeout_seconds}s using model {model_name}"
                    continue
                except requests.RequestException as exc:
                    raise AIAnalysisError(f"AI request failed: {exc}") from exc
                except ValueError as exc:
                    raise AIAnalysisError(str(exc)) from exc

                if not content:
                    last_error = f"AI returned an empty response using model {model_name}."
                    continue

                if expect_json:
                    try:
                        _parse_json_content(content)
                    except json.JSONDecodeError:
                        last_error = f"AI response is not a valid JSON object using model {model_name}."
                        continue
                return content

        raise AIAnalysisError(last_error or "AI request failed.")

    def _post_and_collect_content(
        self,
        *,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout_seconds: int,
        expect_json: bool,
    ) -> str:
        accumulated = ""
        current_messages = list(body["messages"])

        for attempt_index in range(CHAT_MAX_CONTINUATIONS + 1):
            response = self.session.post(url, headers=headers, json={**body, "messages": current_messages}, timeout=(30, timeout_seconds))
            if response.status_code >= 400:
                detail = f"AI request failed with status {response.status_code}: {response.text[:300]}"
                raise ValueError(detail)

            try:
                payload = response.json()
            except ValueError as exc:
                raise ValueError("AI response is not valid JSON.") from exc

            choice = (payload.get("choices") or [{}])[0]
            content = str(((choice.get("message") or {}).get("content")) or "").strip()
            finish_reason = str(choice.get("finish_reason") or "").strip().lower()

            if not content:
                return accumulated.strip()

            accumulated = _append_continuation(accumulated, content)

            if expect_json or finish_reason not in {"length", "max_tokens"} or attempt_index >= CHAT_MAX_CONTINUATIONS:
                return accumulated.strip()

            current_messages = [
                *body["messages"],
                {"role": "assistant", "content": accumulated},
                {"role": "user", "content": CHAT_CONTINUE_PROMPT},
            ]

        return accumulated.strip()


def generate_article_ai_analysis(db: Session, article_id: int) -> dict[str, Any]:
    service = AIAnalysisService()
    service.generate_analysis(db, article_id)
    return get_article_detail(db, article_id).model_dump()


def translate_article_title(db: Session, article_id: int) -> ArticleTitleTranslationResponse:
    service = AIAnalysisService()
    return service.translate_title(db, article_id)


def chat_with_ai(db: Session, message: str, messages: list[AIChatMessage] | None = None) -> str:
    service = AIAnalysisService()
    return service.chat(db, message, messages)


def _get_article(db: Session, article_id: int) -> Article:
    article = db.scalar(
        select(Article)
        .options(joinedload(Article.ai_analysis), joinedload(Article.journal))
        .where(Article.id == article_id)
    )
    if article is None:
        raise ArticleNotFoundError(f"Article {article_id} not found")
    return article


def _validate_settings(settings: AISettingsData) -> None:
    if not settings.base_url.strip():
        raise AISettingsError("AI base URL is not configured.")
    if not settings.api_key.strip():
        raise AISettingsError("AI API key is not configured.")
    if not settings.model.strip():
        raise AISettingsError("AI model is not configured.")


def _build_model_candidates(model_name: str) -> list[str]:
    normalized = model_name.strip()
    candidates = [normalized]
    if normalized.startswith("Pro/"):
        fallback = normalized.removeprefix("Pro/")
        if fallback and fallback not in candidates:
            candidates.append(fallback)
    return candidates



def _build_chat_completion_url(base_url: str) -> str:
    normalized = base_url.strip().rstrip("/")
    if normalized.endswith("/chat/completions"):
        return normalized
    return f"{normalized}/chat/completions"


def _build_analysis_user_prompt(article: Article) -> str:
    keyword_text = article.keywords or "[]"
    return (
        f"Title: {article.title}\n"
        f"Authors: {article.authors or ''}\n"
        f"Journal: {article.journal.name if article.journal else ''}\n"
        f"Year: {article.year or ''}\n"
        f"Volume: {article.volume or ''}\n"
        f"Issue: {article.issue or ''}\n"
        f"DOI: {article.doi or ''}\n"
        f"Keywords(JSON): {keyword_text}\n"
        f"Abstract:\n{article.abstract or ''}\n"
    )


def _build_title_translation_prompt(article: Article) -> str:
    return (
        "Translate this academic paper title into concise Simplified Chinese.\n"
        f"Title: {article.title}\n"
        f"Journal: {article.journal.name if article.journal else ''}\n"
    )


def _parse_json_content(content: str) -> dict[str, Any]:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.S)
        if match:
            return json.loads(match.group(0))
        raise


def _normalize_list(value: Any) -> list[str]:
    if value in (None, "", []):
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except json.JSONDecodeError:
        pass
    return [item.strip() for item in re.split(r"[,;|\n]", text) if item.strip()]


def _normalize_analysis_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "translated_title": str(payload.get("translated_title") or "").strip() or None,
        "translated_abstract": str(payload.get("translated_abstract") or "").strip() or None,
        "research_question": str(payload.get("research_question") or "").strip() or None,
        "research_method": str(payload.get("research_method") or "").strip() or None,
        "key_variables": json.dumps(_normalize_list(payload.get("key_variables")), ensure_ascii=False) or None,
        "causal_relationships": json.dumps(_normalize_list(payload.get("causal_relationships")), ensure_ascii=False) or None,
        "novelty_points": json.dumps(_normalize_list(payload.get("novelty_points")), ensure_ascii=False) or None,
        "overall_evaluation": str(payload.get("overall_evaluation") or "").strip() or None,
        "confidence": _normalize_confidence(payload.get("confidence")),
    }


def _normalize_chat_history(messages: list[AIChatMessage]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for message in messages:
        content = str(message.content).strip()
        if not content:
            continue
        normalized.append({"role": message.role, "content": content})
    return normalized


def _append_continuation(existing: str, new_chunk: str) -> str:
    if not existing:
        return new_chunk.strip()

    current = existing.rstrip()
    incoming = new_chunk.lstrip()
    max_overlap = min(len(current), len(incoming), 120)
    for overlap in range(max_overlap, 0, -1):
        if current[-overlap:] == incoming[:overlap]:
            return f"{current}{incoming[overlap:]}".strip()
    return f"{current}\n{incoming}".strip()


def _normalize_confidence(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(1.0, numeric))


def _save_analysis(db: Session, article: Article, payload: dict[str, Any]) -> None:
    analysis = article.ai_analysis
    if analysis is None:
        analysis = ArticleAIAnalysis(article_id=article.id)
        db.add(analysis)
        article.ai_analysis = analysis

    for field, value in payload.items():
        setattr(analysis, field, value)
    analysis.analyzed_at = datetime.utcnow()

    db.commit()
    db.refresh(analysis)
