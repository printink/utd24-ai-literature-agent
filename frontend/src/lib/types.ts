export type ArticleListItem = {
  article_id: number;
  title: string;
  translated_title: string | null;
  authors: string | null;
  journal_name: string;
  journal_primary_field: string | null;
  journal_secondary_field: string | null;
  year: number | null;
  volume: string | null;
  issue: string | null;
  abstract_preview: string | null;
  keywords: string[];
  saved: boolean;
};

export type ArticleListResponse = {
  items: ArticleListItem[];
  total: number;
  page: number;
  page_size: number;
};

export type ArticleAIAnalysis = {
  translated_title: string | null;
  translated_abstract: string | null;
  research_question: string | null;
  research_method: string | null;
  key_variables: string[];
  causal_relationships: string[];
  novelty_points: string[];
  overall_evaluation: string | null;
  confidence: number | null;
};

export type ArticleDetail = {
  article_id: number;
  title: string;
  translated_title: string | null;
  authors: string | null;
  abstract: string | null;
  article_url: string | null;
  doi: string | null;
  journal_name: string;
  journal_primary_field: string | null;
  journal_secondary_field: string | null;
  year: number | null;
  volume: string | null;
  issue: string | null;
  published_date: string | null;
  keywords: string[];
  saved: boolean;
  ai_analysis: ArticleAIAnalysis | null;
};

export type ArticleSaveResponse = {
  article_id: number;
  saved: boolean;
  updated_at: string | null;
};

export type ArticleMetadataUpdateRequest = {
  abstract?: string | null;
  keywords?: string[] | null;
};

export type ArticleDeleteResponse = {
  article_id: number;
  deleted: boolean;
};

export type ArticleTitleTranslationResponse = {
  article_id: number;
  translated_title: string | null;
  analyzed_at: string | null;
};

export type JournalSummary = {
  id: number;
  name: string;
  short_name: string | null;
  primary_field: string | null;
  secondary_field: string | null;
  source_url: string | null;
  article_count: number;
  scraper_available: boolean;
};

export type JournalListResponse = {
  items: JournalSummary[];
  total: number;
};

export type JournalOption = {
  value: string;
  label: string;
};

export type JournalIssueOptions = {
  journal_id: number;
  journal_name: string;
  short_name: string | null;
  primary_field: string | null;
  secondary_field: string | null;
  years: number[];
  selected_year: number | null;
  volumes: JournalOption[];
  selected_volume: string | null;
  issues: JournalOption[];
  issues_by_volume: Record<string, JournalOption[]>;
};

export type JournalCoveragePoint = {
  year: number | null;
  volume: string | null;
  issue: string | null;
};

export type JournalCoverageItem = {
  journal_id: number;
  journal_name: string;
  short_name: string | null;
  primary_field: string | null;
  secondary_field: string | null;
  article_count: number;
  earliest_in_agent: JournalCoveragePoint;
  latest_in_agent: JournalCoveragePoint;
  latest_available: JournalCoveragePoint;
  latest_checked_at: string | null;
};

export type JournalCoverageResponse = {
  items: JournalCoverageItem[];
  total: number;
};

export type DashboardStat = {
  label: string;
  value: number;
  note: string;
};

export type DashboardHighlight = {
  title: string;
  journal: string;
  journal_primary_field: string | null;
  journal_secondary_field: string | null;
  year: number | null;
  volume: string | null;
  issue: string | null;
  abstract_preview: string | null;
  reason: string;
  primary_href: string;
};

export type DashboardOverview = {
  stats: DashboardStat[];
  highlight: DashboardHighlight | null;
};

export type UpdateJournalRequest = {
  journal_name: string;
  year: number;
  volume?: string;
  issue: number;
};

export type UpdateJournalResponse = {
  journal_name: string;
  total_fetched: number;
  new_inserted: number;
  updated: number;
  skipped: number;
};

export type ClearJournalRequest = {
  journal_name: string;
  year?: number;
  volume?: string;
  issue?: number;
};

export type ClearJournalResponse = {
  journal_name: string;
  deleted: number;
  year: number | null;
  volume: string | null;
  issue: number | null;
};

export type AISettings = {
  provider: string;
  base_url: string;
  api_key: string;
  model: string;
  analysis_prompt: string;
};

export type AISettingsUpdateRequest = Partial<AISettings>;

export type DailyPickResponse = {
  date: string;
  article: ArticleDetail | null;
  reason: string | null;
  analysis_ready: boolean;
  analysis_message: string | null;
};

export type AIChatRequest = {
  message: string;
  messages?: AIChatMessage[];
};

export type AIChatResponse = {
  reply: string;
};

export type AIChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ArticleListFilters = {
  journal?: string;
  year?: string;
  keyword?: string;
  research_field?: string;
  saved_only?: string;
  has_ai_insights?: string;
  sort?: string;
  page?: string;
  page_size?: string;
};
