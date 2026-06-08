import type { ArticleDetail } from "@/lib/types";

type SimpleInsightDisplay = {
  translatedTitle: string | null;
  translatedAbstract: string | null;
  researchQuestion: string | null;
  researchMethod: string | null;
  keyVariables: string[];
  causalRelationships: string[];
  noveltyPoints: string[];
  overallEvaluation: string | null;
};

export function buildArticleInsightDisplay(article: ArticleDetail): SimpleInsightDisplay {
  return {
    translatedTitle: article.ai_analysis?.translated_title ?? article.translated_title,
    translatedAbstract: article.ai_analysis?.translated_abstract ?? null,
    researchQuestion: article.ai_analysis?.research_question ?? null,
    researchMethod: article.ai_analysis?.research_method ?? null,
    keyVariables: article.ai_analysis?.key_variables ?? [],
    causalRelationships: article.ai_analysis?.causal_relationships ?? [],
    noveltyPoints: article.ai_analysis?.novelty_points ?? [],
    overallEvaluation: article.ai_analysis?.overall_evaluation ?? null,
  };
}
