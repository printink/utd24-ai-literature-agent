import { sortOptions } from "@/lib/paper-browser-mock";
import type { ArticleListFilters } from "@/lib/types";

type PaperResultsToolbarProps = {
  total: number;
  filters: ArticleListFilters;
  pageSize: number;
  currentSort: string;
  basePath: string;
};

export function PaperResultsToolbar({
  total,
  filters,
  pageSize,
  currentSort,
  basePath,
}: PaperResultsToolbarProps) {
  return (
    <section className="paper-toolbar">
      <div className="paper-toolbar__summary">
        <p className="paper-toolbar__eyebrow">结果工作区</p>
        <h2>{`${total} 篇论文已载入`}</h2>
        <p>保留真实搜索、研究领域过滤与 AI 完成状态筛选，方便你更快定位值得精读的论文。</p>
      </div>

      <form action={basePath} className="paper-toolbar__controls" method="get">
        <input name="journal" type="hidden" value={filters.journal ?? ""} />
        <input name="year" type="hidden" value={filters.year ?? ""} />
        <input name="research_field" type="hidden" value={filters.research_field ?? ""} />
        <input name="saved_only" type="hidden" value={filters.saved_only ?? ""} />
        <input name="has_ai_insights" type="hidden" value={filters.has_ai_insights ?? ""} />
        <input name="page_size" type="hidden" value={String(pageSize)} />

        <label className="paper-toolbar__search">
          <span>搜索</span>
          <input defaultValue={filters.keyword ?? ""} name="keyword" placeholder="搜索标题、摘要或研究主题..." type="text" />
        </label>

        <label className="paper-toolbar__select">
          <span>排序</span>
          <select defaultValue={currentSort} name="sort">
            {sortOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <button className="action-button action-button--secondary" type="submit">
          更新结果
        </button>
      </form>
    </section>
  );
}
