import type {
  AIChatRequest,
  AIChatResponse,
  AISettings,
  AISettingsUpdateRequest,
  ArticleDeleteResponse,
  ArticleDetail,
  ArticleListFilters,
  ArticleListResponse,
  ArticleMetadataUpdateRequest,
  ArticleSaveResponse,
  ArticleTitleTranslationResponse,
  ClearJournalRequest,
  ClearJournalResponse,
  DailyPickResponse,
  DashboardOverview,
  JournalCoverageItem,
  JournalCoverageResponse,
  JournalIssueOptions,
  JournalListResponse,
  UpdateJournalRequest,
  UpdateJournalResponse,
} from "@/lib/types";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? process.env.API_BASE_URL ?? DEFAULT_API_BASE_URL;
}

function buildQueryString(filters: ArticleListFilters): string {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value && value.trim() !== "") {
      params.set(key, value);
    }
  });

  const query = params.toString();
  return query ? `?${query}` : "";
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    cache: "no-store",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let message = `Request failed for ${path}`;
    try {
      const errorPayload = (await response.json()) as { detail?: string };
      if (errorPayload.detail) {
        message = errorPayload.detail;
      }
    } catch {
      // Ignore non-JSON errors.
    }
    throw new ApiError(message, response.status);
  }

  return (await response.json()) as T;
}

export async function fetchDashboardOverview(): Promise<DashboardOverview> {
  return fetchJson<DashboardOverview>("/dashboard/overview");
}

export async function fetchArticles(filters: ArticleListFilters): Promise<ArticleListResponse> {
  return fetchJson<ArticleListResponse>(`/articles${buildQueryString(filters)}`);
}

export async function fetchArticleDetail(articleId: string): Promise<ArticleDetail> {
  return fetchJson<ArticleDetail>(`/articles/${articleId}`);
}

export async function updateArticleMetadata(articleId: number, payload: ArticleMetadataUpdateRequest): Promise<ArticleDetail> {
  return fetchJson<ArticleDetail>(`/articles/${articleId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteArticle(articleId: number): Promise<ArticleDeleteResponse> {
  return fetchJson<ArticleDeleteResponse>(`/articles/${articleId}`, { method: "DELETE" });
}

export async function saveArticle(articleId: number): Promise<ArticleSaveResponse> {
  return fetchJson<ArticleSaveResponse>(`/articles/${articleId}/save`, { method: "POST" });
}

export async function unsaveArticle(articleId: number): Promise<ArticleSaveResponse> {
  return fetchJson<ArticleSaveResponse>(`/articles/${articleId}/save`, { method: "DELETE" });
}

export async function generateAIAnalysis(articleId: number): Promise<ArticleDetail> {
  return fetchJson<ArticleDetail>(`/articles/${articleId}/ai-analysis`, { method: "POST" });
}

export async function translateArticleTitle(articleId: number): Promise<ArticleTitleTranslationResponse> {
  return fetchJson<ArticleTitleTranslationResponse>(`/articles/${articleId}/translate-title`, { method: "POST" });
}

export async function fetchJournals(): Promise<JournalListResponse> {
  return fetchJson<JournalListResponse>("/journals");
}

export async function fetchJournalIssueOptions(journalId: number, year?: number): Promise<JournalIssueOptions> {
  const params = new URLSearchParams();
  if (year) {
    params.set("year", String(year));
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return fetchJson<JournalIssueOptions>(`/journals/${journalId}/issue-options${suffix}`);
}

export async function fetchJournalCoverage(): Promise<JournalCoverageResponse> {
  return fetchJson<JournalCoverageResponse>("/journals/coverage");
}

export async function refreshJournalCoverage(journalId: number): Promise<JournalCoverageItem> {
  return fetchJson<JournalCoverageItem>(`/journals/${journalId}/coverage/refresh`, { method: "POST" });
}

export async function updateJournalIssue(payload: UpdateJournalRequest): Promise<UpdateJournalResponse> {
  return fetchJson<UpdateJournalResponse>("/update/journal", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function clearJournalArticles(payload: ClearJournalRequest): Promise<ClearJournalResponse> {
  return fetchJson<ClearJournalResponse>("/update/journal/clear", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchAISettings(): Promise<AISettings> {
  return fetchJson<AISettings>("/settings/ai");
}

export async function updateAISettings(payload: AISettingsUpdateRequest): Promise<AISettings> {
  return fetchJson<AISettings>("/settings/ai", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function fetchDailyPick(): Promise<DailyPickResponse> {
  return fetchJson<DailyPickResponse>("/daily-picks/today");
}

export async function chatWithAI(payload: AIChatRequest): Promise<AIChatResponse> {
  return fetchJson<AIChatResponse>("/ai/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
