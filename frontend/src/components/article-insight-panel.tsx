"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";

import { ActionButton } from "@/components/action-button";
import { EmptyState } from "@/components/empty-state";
import { SectionCard } from "@/components/section-card";
import { ApiError, generateAIAnalysis } from "@/lib/api";
import type { ArticleAIAnalysis, ArticleDetail } from "@/lib/types";

type ArticleInsightPanelProps = {
  article: ArticleDetail;
};

const copy = {
  panelTitle: "智能阅读辅助",
  panelSubtitle: "这里会基于论文原文元数据生成中文分析与结构化阅读要点。",
  idle: "生成 AI 分析",
  retry: "重新生成 AI 分析",
  pending: "分析中...",
  emptyTitle: "暂未生成 AI 分析",
  emptyDescription: "点击下方按钮，可生成标题翻译、摘要翻译以及研究问题、方法、变量与创新点的结构化分析。",
  translatedTitle: "标题翻译",
  translatedAbstract: "摘要翻译",
  researchQuestion: "研究问题",
  researchMethod: "研究方法",
  keyVariables: "关键变量",
  causal: "因果关系",
  novelty: "创新点",
  evaluation: "总体评价",
  errorFallback: "AI 分析生成失败，请稍后重试。",
};

function renderList(items: string[]) {
  if (items.length === 0) {
    return <p className="detail-body">-</p>;
  }
  return (
    <ul className="analysis-bullets">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

export function ArticleInsightPanel({ article }: ArticleInsightPanelProps) {
  const router = useRouter();
  const [analysis, setAnalysis] = useState<ArticleAIAnalysis | null>(article.ai_analysis);
  const [isPending, startTransition] = useTransition();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  return (
    <aside className="insight-panel">
      <SectionCard
        title={copy.panelTitle}
        subtitle={copy.panelSubtitle}
        actions={
          <ActionButton
            label={isPending ? copy.pending : analysis ? copy.retry : copy.idle}
            onClick={() => {
              setErrorMessage(null);
              startTransition(async () => {
                try {
                  const response = await generateAIAnalysis(article.article_id);
                  setAnalysis(response.ai_analysis);
                  router.refresh();
                } catch (error) {
                  if (error instanceof ApiError) {
                    setErrorMessage(error.message);
                    return;
                  }
                  setErrorMessage(copy.errorFallback);
                }
              });
            }}
            variant="primary"
          />
        }
      >
        {errorMessage ? <p className="update-status update-status--error">{errorMessage}</p> : null}
        {!analysis ? <EmptyState description={copy.emptyDescription} title={copy.emptyTitle} /> : null}
      </SectionCard>

      {analysis ? (
        <>
          <SectionCard title={copy.translatedTitle}>
            <p className="detail-body">{analysis.translated_title || "-"}</p>
          </SectionCard>

          <SectionCard title={copy.translatedAbstract}>
            <p className="detail-body">{analysis.translated_abstract || "-"}</p>
          </SectionCard>

          <SectionCard title={copy.researchQuestion}>
            <p className="detail-body">{analysis.research_question || "-"}</p>
          </SectionCard>

          <SectionCard title={copy.researchMethod}>
            <p className="detail-body">{analysis.research_method || "-"}</p>
          </SectionCard>

          <SectionCard title={copy.keyVariables}>{renderList(analysis.key_variables || [])}</SectionCard>

          <SectionCard title={copy.causal}>{renderList(analysis.causal_relationships || [])}</SectionCard>

          <SectionCard title={copy.novelty}>{renderList(analysis.novelty_points || [])}</SectionCard>

          <SectionCard title={copy.evaluation}>
            <div className="analysis-evaluation">
              <p className="detail-body">{analysis.overall_evaluation || "-"}</p>
            </div>
          </SectionCard>
        </>
      ) : null}
    </aside>
  );
}
