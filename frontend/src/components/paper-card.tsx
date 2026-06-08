import Link from "next/link";

import { ActionButton } from "@/components/action-button";
import { Badge } from "@/components/badge";
import { SaveArticleButton } from "@/components/save-article-button";
import { TranslateTitleButton } from "@/components/translate-title-button";
import { formatJournalIssueBadge, getFieldBadgeTone, getJournalFieldTags } from "@/lib/journal-display";
import type { ArticleListItem } from "@/lib/types";

type PaperCardProps = {
  article: ArticleListItem;
};

const copy = {
  authorsFallback: "作者信息暂缺",
  abstractFallback: "暂无摘要预览。",
  detail: "查看详情",
};

export function PaperCard({ article }: PaperCardProps) {
  const fieldTags = getJournalFieldTags(article.journal_primary_field, article.journal_secondary_field);

  return (
    <article className="paper-card">
      <div className="paper-card__content">
        <div className="paper-card__meta">
          <Badge tone="accent">{article.journal_name}</Badge>
          <Badge tone="muted">{formatJournalIssueBadge(article.year, article.volume, article.issue)}</Badge>
          {fieldTags.map((field) => (
            <Badge key={field} tone={getFieldBadgeTone(field)}>
              {field}
            </Badge>
          ))}
        </div>

        <div className="paper-card__body">
          <h3>
            <Link href={`/articles/${article.article_id}`}>{article.title}</Link>
          </h3>
          {article.translated_title ? <p className="paper-card__translated-title">{article.translated_title}</p> : null}
          <p className="paper-card__authors">{article.authors ?? copy.authorsFallback}</p>
          <p className="paper-card__abstract">{article.abstract_preview ?? copy.abstractFallback}</p>
          <TranslateTitleButton articleId={article.article_id} initialTranslatedTitle={article.translated_title} />
        </div>
      </div>

      <div className="paper-card__actions">
        <ActionButton href={`/articles/${article.article_id}`} label={copy.detail} variant="primary" />
        <SaveArticleButton articleId={article.article_id} initialSaved={article.saved} variant="ghost" />
      </div>
    </article>
  );
}
