import { ActionButton } from "@/components/action-button";
import { Badge } from "@/components/badge";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { SectionCard } from "@/components/section-card";
import { StatCard } from "@/components/stat-card";
import { formatJournalIssueBadge, getFieldBadgeTone, getJournalFieldTags } from "@/lib/journal-display";
import type { DashboardOverview } from "@/lib/types";

type DashboardPageProps = {
  overview: DashboardOverview;
};

const quickActions = [
  {
    label: "浏览",
    title: "查看全部论文",
    description: "进入完整文献库，按期刊、年份与主题检索，并打开论文详情页。",
    href: "/articles",
  },
  {
    label: "收藏",
    title: "阅读收藏",
    description: "集中查看已经收藏的论文，构建个人阅读池。",
    href: "/saved",
  },
  {
    label: "推荐",
    title: "每日精选",
    description: "查看今天最值得精读的一篇论文，并直接进入 AI 分析结果。",
    href: "/daily-picks",
  },
  {
    label: "同步",
    title: "更新文献库",
    description: "打开更新中心，按期刊期次抓取真实文献并写入本地数据库。",
    href: "/update-center",
  },
] as const;

export function DashboardPage({ overview }: DashboardPageProps) {
  return (
    <main className="workspace-page">
      <PageHeader description="跟踪期刊、浏览论文，并在统一研究工作流中管理阅读与收藏。" title="研究总览" />

      <section aria-label="工作台统计信息" className="stats-grid">
        {overview.stats.map((stat) => (
          <StatCard key={stat.label} label={stat.label} note={stat.note} value={String(stat.value)} />
        ))}
      </section>

      <section className="dashboard-grid">
        <SectionCard actions={<Badge tone="accent">每日自动更新</Badge>} subtitle="系统会从当前数据库中自动挑选今天最值得先读的一篇论文，并尝试补齐 AI 分析。" title="每日精选">
          {overview.highlight ? (
            <article className="highlight-card">
              <div className="highlight-card__meta">
                <Badge>{overview.highlight.journal}</Badge>
                <Badge tone="muted">{formatJournalIssueBadge(overview.highlight.year, overview.highlight.volume, overview.highlight.issue)}</Badge>
                {getJournalFieldTags(overview.highlight.journal_primary_field, overview.highlight.journal_secondary_field).map((field) => (
                  <Badge key={field} tone={getFieldBadgeTone(field)}>
                    {field}
                  </Badge>
                ))}
              </div>
              <h3>{overview.highlight.title}</h3>
              <p className="highlight-card__abstract">{overview.highlight.abstract_preview ?? "摘要预览待补充。"}</p>
              <div className="highlight-card__reason">
                <span>推荐理由</span>
                <p>{overview.highlight.reason}</p>
              </div>
              <div className="highlight-card__actions">
                <ActionButton href={overview.highlight.primary_href} label="阅读论文" variant="primary" />
                <ActionButton href="/daily-picks" label="查看每日精选" variant="secondary" />
              </div>
            </article>
          ) : (
            <EmptyState title="库内还没有可展示的每日精选" description="先去更新中心抓取真实文献，系统会在首页和每日精选页自动刷新推荐。" />
          )}
        </SectionCard>

        <SectionCard subtitle="快速进入下一步研究动作" title="快捷入口">
          <div className="quick-actions-grid">
            {quickActions.map((item) => (
              <a key={item.title} className="quick-action-card" href={item.href}>
                <span className="quick-action-card__label">{item.label}</span>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
              </a>
            ))}
          </div>
        </SectionCard>
      </section>
    </main>
  );
}
