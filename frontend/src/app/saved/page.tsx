import { EmptyState } from "@/components/empty-state";
import { FilterPanel } from "@/components/filter-panel";
import { PageHeader } from "@/components/page-header";
import { PaginationControls } from "@/components/pagination-controls";
import { PaperCard } from "@/components/paper-card";
import { PaperResultsToolbar } from "@/components/paper-results-toolbar";
import { fetchArticles, fetchJournals } from "@/lib/api";
import { getArticleSort } from "@/lib/paper-browser-mock";
import type { ArticleListFilters } from "@/lib/types";

export const dynamic = "force-dynamic";

type SavedPageProps = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

function getJoinedValue(value: string | string[] | undefined): string {
  if (Array.isArray(value)) {
    return value.join(",");
  }
  return value ?? "";
}

function getArrayValue(value: string | string[] | undefined): string[] {
  if (Array.isArray(value)) {
    return value.filter(Boolean);
  }
  return value ? value.split(",").filter(Boolean) : [];
}

function normalizePositiveInt(value: string, fallback: number): number {
  const parsed = Number.parseInt(value, 10);
  if (Number.isNaN(parsed) || parsed < 1) {
    return fallback;
  }
  return parsed;
}

export default async function SavedPage({ searchParams }: SavedPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const selectedJournalNames = getArrayValue(resolvedSearchParams.journal);
  const page = normalizePositiveInt(getJoinedValue(resolvedSearchParams.page), 1);
  const pageSize = normalizePositiveInt(getJoinedValue(resolvedSearchParams.page_size), 10);

  const filters: ArticleListFilters = {
    journal: selectedJournalNames.join(","),
    year: getJoinedValue(resolvedSearchParams.year),
    keyword: getJoinedValue(resolvedSearchParams.keyword),
    research_field: getJoinedValue(resolvedSearchParams.research_field),
    saved_only: "1",
    has_ai_insights: getJoinedValue(resolvedSearchParams.has_ai_insights),
    sort: getJoinedValue(resolvedSearchParams.sort),
    page: String(page),
    page_size: String(pageSize),
  };

  const currentSort = getArticleSort(filters.sort);

  try {
    const [response, journalsResponse] = await Promise.all([
      fetchArticles({
        journal: filters.journal,
        year: filters.year,
        keyword: filters.keyword,
        research_field: filters.research_field,
        saved_only: "1",
        has_ai_insights: filters.has_ai_insights,
        sort: currentSort,
        page: filters.page,
        page_size: filters.page_size,
      }),
      fetchJournals(),
    ]);

    return (
      <main className="workspace-page">
        <PageHeader title="阅读收藏" description="集中查看已经收藏的论文，构建自己的课程与研究阅读池。" />

        <section className="library-layout">
          <FilterPanel
            basePath="/saved"
            filters={filters}
            forceSavedOnly
            journals={journalsResponse.items}
            pageSize={pageSize}
            selectedJournalNames={selectedJournalNames}
          />

          <div className="library-results">
            <PaperResultsToolbar basePath="/saved" currentSort={currentSort} filters={filters} pageSize={pageSize} total={response.total} />

            {response.items.length > 0 ? (
              <div aria-label="阅读收藏结果" className="paper-results-list">
                {response.items.map((article) => (
                  <PaperCard key={article.article_id} article={article} />
                ))}
              </div>
            ) : (
              <EmptyState title="还没有收藏任何论文" description="你可以在全部论文页或论文详情页点击“收藏”，这里会自动汇总。" />
            )}

            <PaginationControls basePath="/saved" filters={filters} page={response.page} pageSize={response.page_size} total={response.total} />
          </div>
        </section>
      </main>
    );
  } catch {
    return (
      <main className="workspace-page">
        <EmptyState title="暂时无法加载阅读收藏" description="请确认后端服务已启动，并检查 /articles?saved_only=1 接口是否可访问。" />
      </main>
    );
  }
}
