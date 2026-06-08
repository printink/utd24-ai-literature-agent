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

type ArticlesPageProps = {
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

export default async function ArticlesPage({ searchParams }: ArticlesPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const selectedJournalNames = getArrayValue(resolvedSearchParams.journal);
  const page = normalizePositiveInt(getJoinedValue(resolvedSearchParams.page), 1);
  const pageSize = normalizePositiveInt(getJoinedValue(resolvedSearchParams.page_size), 10);

  const filters: ArticleListFilters = {
    journal: selectedJournalNames.join(","),
    year: getJoinedValue(resolvedSearchParams.year),
    keyword: getJoinedValue(resolvedSearchParams.keyword),
    research_field: getJoinedValue(resolvedSearchParams.research_field),
    saved_only: getJoinedValue(resolvedSearchParams.saved_only),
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
        saved_only: filters.saved_only,
        has_ai_insights: filters.has_ai_insights,
        sort: currentSort,
        page: filters.page,
        page_size: filters.page_size,
      }),
      fetchJournals(),
    ]);

    return (
      <main className="workspace-page">
        <PageHeader title="全部论文" description="跨期刊浏览论文，快速判断价值，并将重点文献加入阅读收藏。" />

        <section className="library-layout">
          <FilterPanel
            basePath="/articles"
            filters={filters}
            journals={journalsResponse.items}
            pageSize={pageSize}
            selectedJournalNames={selectedJournalNames}
          />

          <div className="library-results">
            <PaperResultsToolbar basePath="/articles" currentSort={currentSort} filters={filters} pageSize={pageSize} total={response.total} />

            {response.items.length > 0 ? (
              <div aria-label="论文搜索结果" className="paper-results-list">
                {response.items.map((article) => (
                  <PaperCard key={article.article_id} article={article} />
                ))}
              </div>
            ) : (
              <EmptyState title="没有匹配的论文结果" description="可以尝试放宽期刊或年份限制，或者换一个更宽泛的关键词继续探索。" />
            )}

            <PaginationControls basePath="/articles" filters={filters} page={response.page} pageSize={response.page_size} total={response.total} />
          </div>
        </section>
      </main>
    );
  } catch {
    return (
      <main className="workspace-page">
        <PageHeader title="全部论文" description="跨期刊浏览论文，快速判断价值，并将重点文献加入阅读收藏。" />

        <section className="library-layout">
          <div className="library-results">
            <EmptyState title="暂时无法加载论文列表" description="请确认 FastAPI 后端运行在 http://127.0.0.1:8000，或检查 NEXT_PUBLIC_API_BASE_URL 配置。" />
          </div>
        </section>
      </main>
    );
  }
}
