import Link from "next/link";

import type { ArticleListFilters } from "@/lib/types";

type PaginationControlsProps = {
  page: number;
  pageSize: number;
  total: number;
  filters: ArticleListFilters;
  basePath: string;
};

function buildPageHref(filters: ArticleListFilters, page: number, pageSize: number, basePath: string): string {
  const params = new URLSearchParams();

  Object.entries({
    journal: filters.journal,
    year: filters.year,
    keyword: filters.keyword,
    research_field: filters.research_field,
    saved_only: filters.saved_only,
    has_ai_insights: filters.has_ai_insights,
    sort: filters.sort,
    page: String(page),
    page_size: String(pageSize),
  }).forEach(([key, value]) => {
    if (value && value.trim() !== "") {
      params.set(key, value);
    }
  });

  return `${basePath}?${params.toString()}`;
}

export function PaginationControls({ page, pageSize, total, filters, basePath }: PaginationControlsProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const hasPrevious = page > 1;
  const hasNext = page < totalPages;

  return (
    <div className="pagination pagination--workspace">
      <div className="pagination__summary">
        <span>{`第 ${page} / ${totalPages} 页`}</span>
        <span>{`共 ${total} 篇论文`}</span>
      </div>

      <div className="pagination__actions">
        {hasPrevious ? (
          <Link className="action-button action-button--ghost" href={buildPageHref(filters, page - 1, pageSize, basePath)}>
            上一页
          </Link>
        ) : (
          <span className="action-button action-button--ghost action-button--disabled">上一页</span>
        )}

        {hasNext ? (
          <Link className="action-button action-button--secondary" href={buildPageHref(filters, page + 1, pageSize, basePath)}>
            下一页
          </Link>
        ) : (
          <span className="action-button action-button--secondary action-button--disabled">下一页</span>
        )}
      </div>
    </div>
  );
}
