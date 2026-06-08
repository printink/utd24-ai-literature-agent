from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AppSetting

SETTING_PROVIDER = "ai.provider"
SETTING_BASE_URL = "ai.base_url"
SETTING_API_KEY = "ai.api_key"
SETTING_MODEL = "ai.model"
SETTING_PROMPT = "ai.analysis_prompt"

DEFAULT_PROVIDER = "siliconflow"
DEFAULT_BASE_URL = "https://api.siliconflow.cn/v1"
DEFAULT_MODEL = "Qwen/Qwen2.5-72B-Instruct"
DEFAULT_ANALYSIS_PROMPT = (
    "你是管理学与信息系统研究助理。请基于给定论文的题目、作者、期刊、摘要与关键词，"
    "输出一个 JSON 对象，不要附加解释。"
    "JSON 字段必须包含：translated_title、translated_abstract、research_question、research_method、"
    "key_variables、causal_relationships、novelty_points、overall_evaluation、confidence。"
    "其中 translated_title 与 translated_abstract 使用简体中文；key_variables、causal_relationships、novelty_points 输出字符串数组；"
    "confidence 输出 0 到 1 之间的小数。若原文无法支持某字段，请返回空字符串或空数组，严禁臆造关键词或结论。"
)


@dataclass
class AISettingsData:
    provider: str = DEFAULT_PROVIDER
    base_url: str = DEFAULT_BASE_URL
    api_key: str = ""
    model: str = DEFAULT_MODEL
    analysis_prompt: str = DEFAULT_ANALYSIS_PROMPT


SETTINGS_MAP = {
    SETTING_PROVIDER: "provider",
    SETTING_BASE_URL: "base_url",
    SETTING_API_KEY: "api_key",
    SETTING_MODEL: "model",
    SETTING_PROMPT: "analysis_prompt",
}


def _normalize_base_url(value: str) -> str:
    normalized = value.strip().rstrip("/")
    if normalized.endswith("/chat/completions"):
        normalized = normalized[: -len("/chat/completions")]
    return normalized


def get_ai_settings(session: Session) -> AISettingsData:
    rows = session.scalars(select(AppSetting).where(AppSetting.key.in_(SETTINGS_MAP.keys()))).all()
    data = AISettingsData()
    for row in rows:
        attr = SETTINGS_MAP.get(row.key)
        if attr:
            value = row.value or getattr(data, attr)
            if attr == "base_url":
                value = _normalize_base_url(value)
            setattr(data, attr, value)
    return data


def update_ai_settings(
    session: Session,
    *,
    provider: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    analysis_prompt: str | None = None,
) -> AISettingsData:
    updates = {
        SETTING_PROVIDER: provider,
        SETTING_BASE_URL: base_url,
        SETTING_API_KEY: api_key,
        SETTING_MODEL: model,
        SETTING_PROMPT: analysis_prompt,
    }

    for key, value in updates.items():
        if value is None:
            continue
        setting = session.get(AppSetting, key)
        normalized = _normalize_base_url(value) if key == SETTING_BASE_URL else value.strip()
        if setting is None:
            setting = AppSetting(key=key, value=normalized)
            session.add(setting)
        else:
            setting.value = normalized

    session.commit()
    return get_ai_settings(session)
