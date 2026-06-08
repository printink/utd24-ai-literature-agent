import Link from "next/link";

import { ActionButton } from "@/components/action-button";
import { ArticleInsightPanel } from "@/components/article-insight-panel";
import { ArticleManagementPanel } from "@/components/article-management-panel";
import { Badge } from "@/components/badge";
import { SaveArticleButton } from "@/components/save-article-button";
import { SectionCard } from "@/components/section-card";
import { formatJournalIssueBadge, getFieldBadgeTone, getJournalFieldTags } from "@/lib/journal-display";
import type { ArticleDetail } from "@/lib/types";

type ArticleDetailViewProps = {
  article: ArticleDetail;
};

const copy = {
  back: "返回论文列表",
  current: "论文详情",
  authorsFallback: "作者信息暂缺",
  journal: "期刊",
  field: "研究领域",
  publishedDate: "发布日期",
  articleUrl: "原文链接",
  empty: "暂无",
  doiFallback: "暂无 DOI",
  articleUrlFallback: "暂无原文链接",
  openSource: "打开原文",
  abstractTitle: "摘要",
  abstractSubtitle: "完整摘要，适合先快速扫读论文核心问题与研究对象。",
  abstractFallback: "暂无摘要。",
  maintainTitle: "手动维护",
  maintainSubtitle: "支持手动修补摘要，也可以直接删除当前论文记录。",
};

export function ArticleDetailView({ article }: ArticleDetailViewProps) {
  const fieldTags = getJournalFieldTags(article.journal_primary_field, article.journal_secondary_field);

  return (
    <div className="detail-workspace">
      <section className="detail-main-column">
        <div className="detail-breadcrumbs">
          <Link className="back-link" href="/articles">
            {copy.back}
          </Link>
          <span className="detail-breadcrumbs__divider">/</span>
          <span className="detail-breadcrumbs__current">{copy.current}</span>
        </div>

        <div className="detail-hero-card">
          <div className="detail-hero-card__meta">
            <Badge tone="accent">{article.journal_name}</Badge>
            <Badge tone="muted">{formatJournalIssueBadge(article.year, article.volume, article.issue)}</Badge>
            {fieldTags.map((field) => (
              <Badge key={field} tone={getFieldBadgeTone(field)}>
                {field}
              </Badge>
            ))}
          </div>

          <div className="detail-hero-card__title">
            <h1>{article.title}</h1>
            {article.translated_title ? <p className="detail-translated-title">{article.translated_title}</p> : null}
            <p>{article.authors ?? copy.authorsFallback}</p>
          </div>

          <div className="detail-overview-grid">
            <div>
              <span className="detail-label">{copy.journal}</span>
              <p>{article.journal_name}</p>
            </div>
            <div>
              <span className="detail-label">{copy.field}</span>
              <p>{fieldTags.length > 0 ? fieldTags.join(" / ") : copy.empty}</p>
            </div>
            <div>
              <span className="detail-label">DOI</span>
              <p>{article.doi ?? copy.doiFallback}</p>
            </div>
            <div>
              <span className="detail-label">{copy.publishedDate}</span>
              <p>{article.published_date ?? copy.empty}</p>
            </div>
            <div>
              <span className="detail-label">{copy.articleUrl}</span>
              <p>{article.article_url ?? copy.articleUrlFallback}</p>
            </div>
          </div>

          <div className="detail-action-bar">
            {article.article_url ? (
              <ActionButton href={article.article_url} label={copy.openSource} rel="noreferrer" target="_blank" variant="primary" />
            ) : (
              <ActionButton label={copy.openSource} variant="primary" />
            )}
            <SaveArticleButton articleId={article.article_id} initialSaved={article.saved} variant="secondary" />
          </div>
        </div>

        <SectionCard subtitle={copy.abstractSubtitle} title={copy.abstractTitle}>
          <p className="detail-body">{article.abstract ?? copy.abstractFallback}</p>
        </SectionCard>

        <SectionCard subtitle={copy.maintainSubtitle} title={copy.maintainTitle}>
          <ArticleManagementPanel article={article} />
        </SectionCard>
      </section>

      <ArticleInsightPanel article={article} />
    </div>
  );
}
