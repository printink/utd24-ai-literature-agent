"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { ActionButton } from "@/components/action-button";
import { Badge } from "@/components/badge";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { SectionCard } from "@/components/section-card";
import {
  ApiError,
  clearJournalArticles,
  fetchJournalCoverage,
  fetchJournalIssueOptions,
  refreshJournalCoverage,
  updateJournalIssue,
} from "@/lib/api";
import type {
  JournalCoverageItem,
  JournalIssueOptions,
  JournalSummary,
  UpdateJournalResponse,
} from "@/lib/types";

type UpdateCenterWorkspaceProps = {
  journals: JournalSummary[];
};

const copy = {
  fieldFallback: "\u7814\u7a76\u9886\u57df\u5f85\u8bc6\u522b",
  none: "\u6682\u65e0",
  loadingSources: "\u6b63\u5728\u8fde\u63a5 Crossref / OpenAlex \u5143\u6570\u636e\u6e90...",
  updateDone: "\u66f4\u65b0\u5b8c\u6210\uff0c\u6587\u732e\u5df2\u5199\u5165\u672c\u5730\u6570\u636e\u5e93\u3002",
  updateFailed: "\u66f4\u65b0\u4e2d\u65ad\uff0c\u8bf7\u68c0\u67e5\u9519\u8bef\u63d0\u793a\u540e\u91cd\u8bd5\u3002",
  issueOptionsError: "\u65e0\u6cd5\u52a0\u8f7d\u8be5\u671f\u520a\u7684\u5e74\u4efd\u548c\u5377\u671f\u4fe1\u606f\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002",
  coverageError: "\u65e0\u6cd5\u52a0\u8f7d\u671f\u520a\u8986\u76d6\u8303\u56f4\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002",
  updateFetch: "\u6b63\u5728\u6293\u53d6\u671f\u520a\u76ee\u5f55\u4e0e\u6587\u7ae0\u5143\u6570\u636e...",
  updateWrite: "\u6b63\u5728\u5199\u5165\u6570\u636e\u5e93\u5e76\u8865\u5168\u6587\u732e\u4fe1\u606f...",
  updateFailure: "\u66f4\u65b0\u5931\u8d25\uff0c\u8bf7\u786e\u8ba4\u540e\u7aef\u670d\u52a1\u5df2\u542f\u52a8\uff0c\u5e76\u7a0d\u540e\u91cd\u8bd5\u3002",
  clearFailure: "\u6e05\u7a7a\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002",
  refreshLatestFailure: "\u5237\u65b0\u671f\u520a\u6700\u65b0\u671f\u6b21\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002",
  pageTitle: "\u66f4\u65b0\u4e2d\u5fc3",
  pageDescription: "\u6309\u671f\u520a\u3001\u5e74\u4efd\u3001Volume \u4e0e Issue \u7cbe\u51c6\u62c9\u53d6\u771f\u5b9e\u6587\u732e\uff0c\u5e76\u5c06\u6570\u636e\u5199\u5165\u672c\u5730\u7814\u7a76\u5e93\u3002",
  viewLibrary: "\u67e5\u770b\u8bba\u6587\u5e93",
  launchTitle: "\u53d1\u8d77\u66f4\u65b0\u4efb\u52a1",
  launchSubtitle: "\u9009\u62e9\u4e00\u4e2a\u5df2\u63a5\u5165\u671f\u520a\uff0c\u7cfb\u7edf\u4f1a\u6839\u636e\u771f\u5b9e\u5143\u6570\u636e\u81ea\u52a8\u8bc6\u522b\u8be5\u520a\u5bf9\u5e94\u5e74\u4efd\u7684 Volume \u548c Issue\u3002",
  journal: "\u671f\u520a",
  year: "\u5e74\u4efd",
  volume: "Volume",
  issue: "Issue",
  chooseYear: "\u8bf7\u9009\u62e9\u5e74\u4efd",
  chooseVolume: "\u8bf7\u9009\u62e9 Volume",
  chooseIssue: "\u8bf7\u9009\u62e9 Issue",
  summaryField: "\u7814\u7a76\u9886\u57df",
  summaryCount: "\u5df2\u5165\u5e93\u6587\u7ae0",
  summaryResult: "\u672c\u6b21\u7ed3\u679c",
  waitUpdate: "\u7b49\u5f85\u5f00\u59cb\u66f4\u65b0",
  progress: "\u66f4\u65b0\u8fdb\u5ea6",
  progressReady: "\u51c6\u5907\u5f00\u59cb\u66f4\u65b0\u4efb\u52a1\u3002",
  update: "\u5f00\u59cb\u66f4\u65b0",
  updating: "\u6b63\u5728\u66f4\u65b0...",
  clearSelection: "\u6e05\u7a7a\u5f53\u524d\u6240\u9009\u6570\u636e",
  clearing: "\u6e05\u7a7a\u4e2d...",
  reset: "\u91cd\u7f6e\u8868\u5355",
  noAdapterTitle: "\u5f53\u524d\u6ca1\u6709\u53ef\u7528\u7684\u6570\u636e\u9002\u914d\u5668",
  noAdapterDescription: "\u8bf7\u5148\u5728\u540e\u7aef\u63a5\u5165\u81f3\u5c11\u4e00\u4e2a\u53ef\u6293\u53d6\u7684 UTD24 \u671f\u520a\uff0c\u518d\u56de\u6765\u53d1\u8d77\u66f4\u65b0\u3002",
  coverageTitle: "\u671f\u520a\u6536\u5f55\u8303\u56f4",
  coverageSubtitle: "\u5c55\u793a\u6bcf\u672c\u671f\u520a\u5728\u672c Agent \u4e2d\u6700\u65e9/\u6700\u65b0\u6536\u5f55\u7684\u671f\u6b21\uff0c\u4ee5\u53ca\u5f53\u524d\u5916\u90e8\u5143\u6570\u636e\u53ef\u8bc6\u522b\u5230\u7684\u6700\u65b0\u671f\u6b21\u3002",
  refreshHint: "\u9010\u520a\u5237\u65b0\u53ef\u66f4\u65b0\u5f53\u524d\u6700\u65b0\u671f\u6b21",
  allFields: "\u5168\u90e8\u9886\u57df",
  fieldLabel: "\u7814\u7a76\u9886\u57df",
  reloadTable: "\u91cd\u65b0\u8f7d\u5165\u8868\u683c",
  reloadingTable: "\u91cd\u65b0\u8f7d\u5165\u4e2d...",
  thJournal: "\u671f\u520a",
  thField: "\u7814\u7a76\u9886\u57df",
  thEarliest: "\u672c Agent \u6700\u65e9",
  thLatest: "\u672c Agent \u6700\u65b0",
  thRemote: "\u5f53\u524d\u6700\u65b0\u671f\u6b21",
  thCount: "\u6587\u7ae0\u6570",
  thAction: "\u64cd\u4f5c",
  refresh: "\u5237\u65b0",
  refreshing: "\u5237\u65b0\u4e2d...",
  notRefreshed: "\u5c1a\u672a\u5237\u65b0",
  refreshedAt: "\u66f4\u65b0\u4e8e",
  noCoverageTitle: "\u5f53\u524d\u7b5b\u9009\u6761\u4ef6\u4e0b\u6ca1\u6709\u5339\u914d\u7684\u671f\u520a",
  noCoverageDescription: "\u53ef\u4ee5\u5207\u6362\u7814\u7a76\u9886\u57df\uff0c\u6216\u70b9\u51fb\u201c\u91cd\u65b0\u8f7d\u5165\u8868\u683c\u201d\u67e5\u770b\u5168\u90e8\u671f\u520a\u3002",
};

function getFieldLabel(journal: { primary_field?: string | null; secondary_field?: string | null } | null): string {
  if (!journal) {
    return copy.fieldFallback;
  }
  return [journal.primary_field, journal.secondary_field].filter(Boolean).join(" / ") || copy.fieldFallback;
}

function formatCoverage(point: { year: number | null; volume: string | null; issue: string | null }): string {
  if (!point.year && !point.volume && !point.issue) {
    return copy.none;
  }
  return `${point.year ?? "-"}-V.${point.volume ?? "-"}-I.${point.issue ?? "-"}`;
}

export function UpdateCenterWorkspace({ journals }: UpdateCenterWorkspaceProps) {
  const router = useRouter();
  const availableJournals = useMemo(() => journals.filter((journal) => journal.scraper_available), [journals]);
  const [selectedJournalId, setSelectedJournalId] = useState<number | null>(availableJournals[0]?.id ?? null);
  const [year, setYear] = useState("");
  const [volume, setVolume] = useState("");
  const [issue, setIssue] = useState("");
  const [options, setOptions] = useState<JournalIssueOptions | null>(null);
  const [coverageItems, setCoverageItems] = useState<JournalCoverageItem[]>([]);
  const [coverageFieldFilter, setCoverageFieldFilter] = useState("");
  const [isCoverageLoading, setIsCoverageLoading] = useState(false);
  const [coverageErrorMessage, setCoverageErrorMessage] = useState("");
  const [refreshingCoverageId, setRefreshingCoverageId] = useState<number | null>(null);
  const [isOptionsLoading, setIsOptionsLoading] = useState(false);
  const [optionsErrorMessage, setOptionsErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isClearing, setIsClearing] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [result, setResult] = useState<UpdateJournalResponse | null>(null);
  const [progressValue, setProgressValue] = useState(0);
  const [progressLabel, setProgressLabel] = useState("");

  const progressTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const selectedJournal = useMemo(
    () => availableJournals.find((journal) => journal.id === selectedJournalId) ?? null,
    [availableJournals, selectedJournalId],
  );
  const currentIssueOptions = options?.issues_by_volume[volume] ?? [];
  const coverageFieldOptions = useMemo(
    () => Array.from(new Set(coverageItems.map((item) => getFieldLabel(item)).filter((label) => label !== copy.fieldFallback))).sort((a, b) => a.localeCompare(b, "zh-CN")),
    [coverageItems],
  );
  const filteredCoverageItems = useMemo(
    () => (coverageFieldFilter ? coverageItems.filter((item) => getFieldLabel(item) === coverageFieldFilter) : coverageItems),
    [coverageItems, coverageFieldFilter],
  );

  function clearProgressTimer() {
    if (progressTimerRef.current) {
      clearInterval(progressTimerRef.current);
      progressTimerRef.current = null;
    }
  }

  function startProgress() {
    clearProgressTimer();
    setProgressValue(8);
    setProgressLabel(copy.loadingSources);
    progressTimerRef.current = setInterval(() => {
      setProgressValue((current) => {
        if (current >= 88) {
          return current;
        }
        return Math.min(88, current + Math.floor(Math.random() * 9) + 3);
      });
    }, 650);
  }

  function finishProgress(success: boolean) {
    clearProgressTimer();
    setProgressValue(100);
    setProgressLabel(success ? copy.updateDone : copy.updateFailed);
  }

  function syncOptionState(payload: JournalIssueOptions, requestedYear?: number) {
    setOptions(payload);
    const nextYear = requestedYear ?? payload.selected_year ?? payload.years[0];
    const nextYearText = nextYear ? String(nextYear) : "";
    setYear(nextYearText);

    const preferredVolume =
      volume && payload.issues_by_volume[volume]
        ? volume
        : payload.selected_volume ?? payload.volumes[0]?.value ?? "";
    setVolume(preferredVolume);

    const nextIssues = payload.issues_by_volume[preferredVolume] ?? [];
    const preferredIssue = nextIssues.some((option) => option.value === issue) ? issue : nextIssues[0]?.value ?? "";
    setIssue(preferredIssue);
  }

  async function loadCoverage() {
    setIsCoverageLoading(true);
    setCoverageErrorMessage("");
    try {
      const response = await fetchJournalCoverage();
      setCoverageItems(response.items);
    } catch (error) {
      setCoverageItems([]);
      if (error instanceof ApiError) {
        setCoverageErrorMessage(error.message);
      } else {
        setCoverageErrorMessage(copy.coverageError);
      }
    } finally {
      setIsCoverageLoading(false);
    }
  }

  async function loadIssueOptions(journalId: number, requestedYear?: number) {
    setIsOptionsLoading(true);
    setOptionsErrorMessage("");

    try {
      const payload = await fetchJournalIssueOptions(journalId, requestedYear);
      syncOptionState(payload, requestedYear);
    } catch (error) {
      setOptions(null);
      setVolume("");
      setIssue("");
      if (error instanceof ApiError) {
        setOptionsErrorMessage(error.message);
      } else {
        setOptionsErrorMessage(copy.issueOptionsError);
      }
    } finally {
      setIsOptionsLoading(false);
    }
  }

  useEffect(() => {
    if (selectedJournalId) {
      void loadIssueOptions(selectedJournalId);
    }
    void loadCoverage();
    return () => {
      clearProgressTimer();
    };
  }, [selectedJournalId]);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedJournal || !year || !issue) {
      return;
    }

    setIsSubmitting(true);
    setErrorMessage("");
    setSuccessMessage("");
    startProgress();

    try {
      setProgressLabel(copy.updateFetch);
      const response = await updateJournalIssue({
        journal_name: selectedJournal.name,
        year: Number(year),
        volume: volume.trim() || undefined,
        issue: Number(issue),
      });
      setProgressLabel(copy.updateWrite);
      setResult(response);
      setSuccessMessage(`\u66f4\u65b0\u5b8c\u6210\uff1a\u6293\u53d6 ${response.total_fetched} \u7bc7\uff0c\u65b0\u589e ${response.new_inserted} \u7bc7\uff0c\u66f4\u65b0 ${response.updated} \u7bc7\u3002`);
      finishProgress(true);
      await loadCoverage();
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.message);
      } else {
        setErrorMessage(copy.updateFailure);
      }
      setResult(null);
      finishProgress(false);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleClearSelected() {
    if (!selectedJournal) {
      return;
    }

    const hasSpecificIssue = Boolean(year && volume && issue);
    const confirmed = window.confirm(
      hasSpecificIssue
        ? `\u786e\u8ba4\u6e05\u7a7a ${selectedJournal.name} ${year}-V.${volume}-I.${issue} \u7684\u672c\u5730\u6587\u732e\u5417\uff1f\n\n\u6b64\u64cd\u4f5c\u4e0d\u53ef\u64a4\u9500\u3002`
        : `\u786e\u8ba4\u6e05\u7a7a ${selectedJournal.name} \u5728\u672c Agent \u4e2d\u7684\u5168\u90e8\u6587\u732e\u5417\uff1f\n\n\u6b64\u64cd\u4f5c\u4e0d\u53ef\u64a4\u9500\u3002`,
    );
    if (!confirmed) {
      return;
    }

    setIsClearing(true);
    setErrorMessage("");
    setSuccessMessage("");
    try {
      const response = await clearJournalArticles({
        journal_name: selectedJournal.name,
        year: hasSpecificIssue ? Number(year) : undefined,
        volume: hasSpecificIssue ? volume : undefined,
        issue: hasSpecificIssue ? Number(issue) : undefined,
      });
      setResult(null);
      setSuccessMessage(`\u5df2\u6e05\u7a7a ${response.deleted} \u7bc7\u6587\u732e\u3002`);
      await loadCoverage();
      if (selectedJournalId) {
        await loadIssueOptions(selectedJournalId, year ? Number(year) : undefined);
      }
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.message);
      } else {
        setErrorMessage(copy.clearFailure);
      }
    } finally {
      setIsClearing(false);
    }
  }

  async function handleRefreshCoverage(journalId: number) {
    setRefreshingCoverageId(journalId);
    setCoverageErrorMessage("");
    try {
      const refreshed = await refreshJournalCoverage(journalId);
      setCoverageItems((current) => current.map((item) => (item.journal_id === journalId ? refreshed : item)));
    } catch (error) {
      if (error instanceof ApiError) {
        setCoverageErrorMessage(error.message);
      } else {
        setCoverageErrorMessage(copy.refreshLatestFailure);
      }
    } finally {
      setRefreshingCoverageId(null);
    }
  }

  return (
    <main className="workspace-page">
      <PageHeader
        title={copy.pageTitle}
        description={copy.pageDescription}
        actions={<ActionButton href="/articles" label={copy.viewLibrary} variant="secondary" />}
      />

      <section className="update-center-layout update-center-layout--single">
        <SectionCard title={copy.launchTitle} subtitle={copy.launchSubtitle}>
          {availableJournals.length > 0 ? (
            <form className="update-form" onSubmit={handleSubmit}>
              <div className="update-form__grid">
                <label className="field field--full">
                  <span>{copy.journal}</span>
                  <select
                    disabled={isSubmitting || isClearing}
                    onChange={(event) => {
                      setSelectedJournalId(Number(event.target.value));
                      setYear("");
                      setVolume("");
                      setIssue("");
                      setErrorMessage("");
                      setSuccessMessage("");
                      setResult(null);
                    }}
                    value={selectedJournalId ?? ""}
                  >
                    {availableJournals.map((journal) => (
                      <option key={journal.id} value={journal.id}>
                        {journal.name}
                        {journal.short_name ? ` (${journal.short_name})` : ""}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span>{copy.year}</span>
                  <select
                    disabled={isSubmitting || isClearing || isOptionsLoading || !options?.years.length}
                    onChange={(event) => {
                      const nextYear = event.target.value;
                      setYear(nextYear);
                      if (selectedJournalId && nextYear) {
                        void loadIssueOptions(selectedJournalId, Number(nextYear));
                      }
                    }}
                    value={year}
                  >
                    <option value="">{copy.chooseYear}</option>
                    {(options?.years ?? []).map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span>{copy.volume}</span>
                  <select
                    disabled={isSubmitting || isClearing || isOptionsLoading || !options?.volumes.length}
                    onChange={(event) => {
                      const nextVolume = event.target.value;
                      setVolume(nextVolume);
                      const nextIssues = options?.issues_by_volume[nextVolume] ?? [];
                      setIssue(nextIssues[0]?.value ?? "");
                    }}
                    value={volume}
                  >
                    <option value="">{copy.chooseVolume}</option>
                    {(options?.volumes ?? []).map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="field">
                  <span>{copy.issue}</span>
                  <select
                    disabled={isSubmitting || isClearing || isOptionsLoading || currentIssueOptions.length === 0}
                    onChange={(event) => setIssue(event.target.value)}
                    value={issue}
                  >
                    <option value="">{copy.chooseIssue}</option>
                    {currentIssueOptions.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="update-form__summary">
                <div className="update-form__summary-item">
                  <span>{copy.summaryField}</span>
                  <strong>{getFieldLabel(selectedJournal)}</strong>
                </div>
                <div className="update-form__summary-item">
                  <span>{copy.summaryCount}</span>
                  <strong>{selectedJournal?.article_count ?? 0}</strong>
                </div>
                <div className="update-form__summary-item">
                  <span>{copy.summaryResult}</span>
                  <strong>{result ? `\u6293\u53d6 ${result.total_fetched} / \u65b0\u589e ${result.new_inserted}` : copy.waitUpdate}</strong>
                </div>
              </div>

              {progressValue > 0 ? (
                <div className="update-progress">
                  <div className="update-progress__header">
                    <span>{copy.progress}</span>
                    <strong>{progressValue}%</strong>
                  </div>
                  <div aria-hidden className="update-progress__track">
                    <div className="update-progress__bar" style={{ width: `${progressValue}%` }} />
                  </div>
                  <p>{progressLabel || copy.progressReady}</p>
                </div>
              ) : null}

              <div className="update-form__actions">
                <button
                  className="action-button action-button--primary"
                  disabled={isSubmitting || isClearing || isOptionsLoading || !selectedJournal || !year || !volume || !issue}
                  type="submit"
                >
                  {isSubmitting ? copy.updating : copy.update}
                </button>
                <button
                  className="action-button action-button--ghost"
                  disabled={isSubmitting || isClearing || !selectedJournal}
                  onClick={() => void handleClearSelected()}
                  type="button"
                >
                  {isClearing ? copy.clearing : copy.clearSelection}
                </button>
                <button
                  className="action-button action-button--ghost"
                  onClick={() => {
                    const firstJournalId = availableJournals[0]?.id ?? null;
                    setSelectedJournalId(firstJournalId);
                    setYear("");
                    setVolume("");
                    setIssue("");
                    setErrorMessage("");
                    setSuccessMessage("");
                    setOptionsErrorMessage("");
                    setResult(null);
                    setProgressValue(0);
                    setProgressLabel("");
                    if (firstJournalId) {
                      void loadIssueOptions(firstJournalId);
                    }
                  }}
                  type="button"
                >
                  {copy.reset}
                </button>
              </div>
            </form>
          ) : (
            <EmptyState title={copy.noAdapterTitle} description={copy.noAdapterDescription} />
          )}

          {optionsErrorMessage ? <p className="update-status update-status--error">{optionsErrorMessage}</p> : null}
          {errorMessage ? <p className="update-status update-status--error">{errorMessage}</p> : null}
          {successMessage ? <p className="update-status update-status--success">{successMessage}</p> : null}
        </SectionCard>
      </section>

      <SectionCard actions={<Badge tone="muted">{copy.refreshHint}</Badge>} title={copy.coverageTitle} subtitle={copy.coverageSubtitle}>
        <div className="coverage-toolbar">
          <label className="field coverage-toolbar__field">
            <span>{copy.fieldLabel}</span>
            <select onChange={(event) => setCoverageFieldFilter(event.target.value)} value={coverageFieldFilter}>
              <option value="">{copy.allFields}</option>
              {coverageFieldOptions.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
          <ActionButton label={isCoverageLoading ? copy.reloadingTable : copy.reloadTable} onClick={() => void loadCoverage()} variant="secondary" />
        </div>

        {coverageErrorMessage ? <p className="update-status update-status--error">{coverageErrorMessage}</p> : null}
        {filteredCoverageItems.length > 0 ? (
          <div className="coverage-table-wrapper">
            <table className="coverage-table">
              <thead>
                <tr>
                  <th>{copy.thJournal}</th>
                  <th>{copy.thField}</th>
                  <th>{copy.thEarliest}</th>
                  <th>{copy.thLatest}</th>
                  <th>{copy.thRemote}</th>
                  <th>{copy.thCount}</th>
                  <th>{copy.thAction}</th>
                </tr>
              </thead>
              <tbody>
                {filteredCoverageItems.map((item) => (
                  <tr key={item.journal_id}>
                    <td>
                      <div className="coverage-table__journal">
                        <strong>{item.journal_name}</strong>
                        {item.short_name ? <span>{item.short_name}</span> : null}
                      </div>
                    </td>
                    <td>{getFieldLabel(item)}</td>
                    <td>{formatCoverage(item.earliest_in_agent)}</td>
                    <td>{formatCoverage(item.latest_in_agent)}</td>
                    <td>
                      <div className="coverage-table__latest">
                        <span>{formatCoverage(item.latest_available)}</span>
                        <small>{item.latest_checked_at ? `${copy.refreshedAt} ${new Date(item.latest_checked_at).toLocaleString("zh-CN")}` : copy.notRefreshed}</small>
                      </div>
                    </td>
                    <td>{item.article_count}</td>
                    <td>
                      <button
                        className="action-button action-button--ghost"
                        disabled={refreshingCoverageId === item.journal_id}
                        onClick={() => void handleRefreshCoverage(item.journal_id)}
                        type="button"
                      >
                        {refreshingCoverageId === item.journal_id ? copy.refreshing : copy.refresh}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState title={copy.noCoverageTitle} description={copy.noCoverageDescription} />
        )}
      </SectionCard>
    </main>
  );
}
