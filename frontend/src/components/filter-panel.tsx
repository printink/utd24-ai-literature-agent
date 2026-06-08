import Link from "next/link";

import { buildFilterResetHref, researchFieldOptions } from "@/lib/paper-browser-mock";
import type { ArticleListFilters, JournalSummary } from "@/lib/types";

type FilterPanelProps = {
  filters: ArticleListFilters;
  pageSize: number;
  journals: JournalSummary[];
  selectedJournalNames: string[];
  basePath: string;
  forceSavedOnly?: boolean;
};

const copy = {
  allJournals: "\u5168\u90e8\u671f\u520a",
  selectedPrefix: "\u5df2\u9009\u62e9",
  selectedSuffix: "\u672c\u671f\u520a",
  eyebrow: "\u7b5b\u9009\u63a7\u5236\u53f0",
  title: "\u7814\u7a76\u8fc7\u6ee4\u5668",
  description: "\u5148\u7528\u671f\u520a\u3001\u5e74\u4efd\u4e0e\u7814\u7a76\u9886\u57df\u7f29\u5c0f\u8303\u56f4\uff0c\u518d\u5728\u53f3\u4fa7\u5de5\u4f5c\u533a\u5feb\u901f\u641c\u7d22\u3002",
  journal: "\u671f\u520a",
  year: "\u5e74\u4efd",
  field: "\u7814\u7a76\u9886\u57df",
  allFields: "\u5168\u90e8\u9886\u57df",
  fieldFallback: "\u7814\u7a76\u9886\u57df\u5f85\u8865\u5145",
  savedOnly: "\u4ec5\u770b\u5df2\u6536\u85cf",
  savedOnlyNote: "\u76f4\u63a5\u7b5b\u51fa\u5df2\u7ecf\u52a0\u5165\u9605\u8bfb\u6536\u85cf\u7684\u8bba\u6587\u3002",
  aiOnly: "\u4ec5\u770b\u5df2\u5b8c\u6210 AI \u5206\u6790",
  aiOnlyNote: "\u7528\u4e8e\u5feb\u901f\u7b5b\u51fa\u5df2\u751f\u6210 AI \u7ffb\u8bd1\u4e0e\u7ed3\u6784\u5316\u5206\u6790\u7684\u6587\u732e\u3002",
  apply: "\u5e94\u7528\u7b5b\u9009",
  reset: "\u6e05\u7a7a\u7b5b\u9009",
};

function isChecked(value: string | undefined): boolean {
  return value === "1";
}

function getSelectedJournalSummary(selectedJournalNames: string[]): string {
  if (selectedJournalNames.length === 0) {
    return copy.allJournals;
  }
  if (selectedJournalNames.length <= 2) {
    return selectedJournalNames.join("\u3001");
  }
  return `${copy.selectedPrefix} ${selectedJournalNames.length} ${copy.selectedSuffix}`;
}

function buildJournalFieldLabel(journal: JournalSummary): string {
  const fields = [journal.primary_field, journal.secondary_field].filter(Boolean);
  return fields.length > 0 ? fields.join(" / ") : copy.fieldFallback;
}

export function FilterPanel({
  filters,
  pageSize,
  journals,
  selectedJournalNames,
  basePath,
  forceSavedOnly = false,
}: FilterPanelProps) {
  return (
    <aside className="library-filter-panel">
      <div className="library-filter-panel__header">
        <p className="library-filter-panel__eyebrow">{copy.eyebrow}</p>
        <h2>{copy.title}</h2>
        <p>{copy.description}</p>
      </div>

      <form action={basePath} className="library-filter-form" method="get">
        <input name="keyword" type="hidden" value={filters.keyword ?? ""} />
        <input name="sort" type="hidden" value={filters.sort ?? "latest"} />
        <input name="page_size" type="hidden" value={String(pageSize)} />
        {forceSavedOnly ? <input name="saved_only" type="hidden" value="1" /> : null}

        <div className="field">
          <span>{copy.journal}</span>
          <details className="filter-multiselect">
            <summary>{getSelectedJournalSummary(selectedJournalNames)}</summary>
            <div className="filter-multiselect__panel">
              {journals.map((journal) => {
                const checked = selectedJournalNames.includes(journal.name);
                return (
                  <label className="filter-multiselect__option" key={journal.id}>
                    <input defaultChecked={checked} name="journal" type="checkbox" value={journal.name} />
                    <div>
                      <strong>{journal.name}</strong>
                      <span>{buildJournalFieldLabel(journal)}</span>
                    </div>
                  </label>
                );
              })}
            </div>
          </details>
        </div>

        <label className="field">
          <span>{copy.year}</span>
          <input defaultValue={filters.year ?? ""} max="2100" min="1900" name="year" placeholder="2025" type="number" />
        </label>

        <label className="field">
          <span>{copy.field}</span>
          <select defaultValue={filters.research_field ?? ""} name="research_field">
            {researchFieldOptions.map((option) => (
              <option key={option || "all"} value={option}>
                {option || copy.allFields}
              </option>
            ))}
          </select>
        </label>

        <div className="filter-toggle-group">
          <label className="filter-toggle">
            <input
              defaultChecked={forceSavedOnly || isChecked(filters.saved_only)}
              disabled={forceSavedOnly}
              name="saved_only"
              type="checkbox"
              value="1"
            />
            <div>
              <strong>{copy.savedOnly}</strong>
              <span>{copy.savedOnlyNote}</span>
            </div>
          </label>

          <label className="filter-toggle">
            <input defaultChecked={isChecked(filters.has_ai_insights)} name="has_ai_insights" type="checkbox" value="1" />
            <div>
              <strong>{copy.aiOnly}</strong>
              <span>{copy.aiOnlyNote}</span>
            </div>
          </label>
        </div>

        <div className="library-filter-panel__actions">
          <button className="action-button action-button--primary" type="submit">
            {copy.apply}
          </button>
          <Link className="action-button action-button--ghost" href={buildFilterResetHref(filters, basePath, forceSavedOnly)}>
            {copy.reset}
          </Link>
        </div>
      </form>
    </aside>
  );
}
