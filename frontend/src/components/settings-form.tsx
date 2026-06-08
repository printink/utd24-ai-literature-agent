"use client";

import { useState, useTransition } from "react";

import { ActionButton } from "@/components/action-button";
import { EmptyState } from "@/components/empty-state";
import { SectionCard } from "@/components/section-card";
import { ApiError, updateAISettings } from "@/lib/api";
import type { AISettings } from "@/lib/types";

type SettingsFormProps = {
  initialSettings: AISettings;
};

const copy = {
  save: "保存设置",
  saving: "保存中...",
  success: "AI 设置已保存，后续标题翻译和论文分析都会使用新的配置。",
  provider: "AI 服务商",
  baseUrl: "API Base URL",
  apiKey: "API Key",
  model: "模型名称",
  prompt: "AI 分析 Prompt",
  providerHint: "当前默认按硅基流动兼容的 OpenAI Chat Completions 接口调用。",
  promptHint: "建议保持 JSON 输出要求，方便后端稳定解析标题翻译、摘要翻译和结构化分析字段。",
};

export function SettingsForm({ initialSettings }: SettingsFormProps) {
  const [provider, setProvider] = useState(initialSettings.provider);
  const [baseUrl, setBaseUrl] = useState(initialSettings.base_url);
  const [apiKey, setApiKey] = useState(initialSettings.api_key);
  const [model, setModel] = useState(initialSettings.model);
  const [analysisPrompt, setAnalysisPrompt] = useState(initialSettings.analysis_prompt);
  const [message, setMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  return (
    <div className="settings-grid">
      <SectionCard
        title="AI 接入配置"
        subtitle="配置硅基流动或其他兼容 OpenAI Chat Completions 的接口。"
      >
        <form
          className="settings-form"
          onSubmit={(event) => {
            event.preventDefault();
            setMessage(null);
            setErrorMessage(null);
            startTransition(async () => {
              try {
                const response = await updateAISettings({
                  provider,
                  base_url: baseUrl,
                  api_key: apiKey,
                  model,
                  analysis_prompt: analysisPrompt,
                });
                setProvider(response.provider);
                setBaseUrl(response.base_url);
                setApiKey(response.api_key);
                setModel(response.model);
                setAnalysisPrompt(response.analysis_prompt);
                setMessage(copy.success);
              } catch (error) {
                if (error instanceof ApiError) {
                  setErrorMessage(error.message);
                  return;
                }
                setErrorMessage("保存 AI 设置时发生未知错误。请稍后重试。");
              }
            });
          }}
        >
          <label className="settings-form__field">
            <span>{copy.provider}</span>
            <input onChange={(event) => setProvider(event.target.value)} type="text" value={provider} />
            <small>{copy.providerHint}</small>
          </label>

          <label className="settings-form__field">
            <span>{copy.baseUrl}</span>
            <input onChange={(event) => setBaseUrl(event.target.value)} type="text" value={baseUrl} />
          </label>

          <label className="settings-form__field">
            <span>{copy.apiKey}</span>
            <input onChange={(event) => setApiKey(event.target.value)} type="password" value={apiKey} />
          </label>

          <label className="settings-form__field">
            <span>{copy.model}</span>
            <input onChange={(event) => setModel(event.target.value)} type="text" value={model} />
          </label>

          <label className="settings-form__field settings-form__field--full">
            <span>{copy.prompt}</span>
            <textarea onChange={(event) => setAnalysisPrompt(event.target.value)} value={analysisPrompt} />
            <small>{copy.promptHint}</small>
          </label>

          {message ? <p className="update-status update-status--success">{message}</p> : null}
          {errorMessage ? <p className="update-status update-status--error">{errorMessage}</p> : null}

          <div className="settings-form__actions">
            <ActionButton label={isPending ? copy.saving : copy.save} type="submit" variant="primary" />
          </div>
        </form>
      </SectionCard>

      <SectionCard
        title="使用说明"
        subtitle="让 AI 输出更稳定的几个建议。"
      >
        <div className="settings-guidance">
          <p>1. 确认 Base URL 指向硅基流动的 OpenAI 兼容接口，例如 `https://api.siliconflow.cn/v1`。</p>
          <p>2. Prompt 中尽量保留 JSON 输出字段要求，避免返回长段自然语言导致解析失败。</p>
          <p>3. 列表页的“AI翻译标题”和详情页的“生成 AI 分析”都会读取这里的模型与 API Key。</p>
        </div>
      </SectionCard>
    </div>
  );
}
