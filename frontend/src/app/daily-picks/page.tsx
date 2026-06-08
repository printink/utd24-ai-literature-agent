import { Badge } from "@/components/badge";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { SectionCard } from "@/components/section-card";
import { fetchDailyPick } from "@/lib/api";
import { formatJournalIssueBadge, getFieldBadgeTone, getJournalFieldTags } from "@/lib/journal-display";

export const dynamic = "force-dynamic";

export default async function DailyPicksPage() {
  try {
    const dailyPick = await fetchDailyPick();

    return (
      <main className="workspace-page">
        <PageHeader title="每日精选" description="系统会从当前数据库中自动挑选今天最值得精读的一篇论文，并尽量先生成 AI 分析。" />

        {dailyPick.article ? (
          <section className="daily-pick-layout">
            <SectionCard title="今日推荐论文" subtitle={`推荐日期：${dailyPick.date}`}>
              <article className="highlight-card">
                <div className="highlight-card__meta">
                  <Badge>{dailyPick.article.journal_name}</Badge>
                  <Badge tone="muted">{formatJournalIssueBadge(dailyPick.article.year, dailyPick.article.volume, dailyPick.article.issue)}</Badge>
                  {getJournalFieldTags(dailyPick.article.journal_primary_field, dailyPick.article.journal_secondary_field).map((field) => (
                    <Badge key={field} tone={getFieldBadgeTone(field)}>
                      {field}
                    </Badge>
                  ))}
                </div>
                <h3>{dailyPick.article.title}</h3>
                {dailyPick.article.translated_title ? <p className="paper-card__translated-title">{dailyPick.article.translated_title}</p> : null}
                <p className="highlight-card__abstract">
                  {dailyPick.article.ai_analysis?.translated_abstract || dailyPick.article.abstract || "摘要暂未补充。"}
                </p>
                <div className="highlight-card__reason">
                  <span>推荐理由</span>
                  <p>{dailyPick.reason || "今天适合优先精读这篇论文。"}</p>
                </div>
                <div className="highlight-card__actions">
                  <a className="action-button action-button--primary" href={`/articles/${dailyPick.article.article_id}`}>
                    阅读详情
                  </a>
                </div>
              </article>
            </SectionCard>

            <SectionCard title="AI 分析状态" subtitle="每日精选会优先尝试自动生成 AI 分析。">
              <div className="daily-pick-status">
                <Badge tone={dailyPick.analysis_ready ? "accent" : "muted"}>{dailyPick.analysis_ready ? "分析已就绪" : "分析待补充"}</Badge>
                <p>{dailyPick.analysis_message || "当前没有额外状态信息。"}</p>
              </div>
            </SectionCard>
          </section>
        ) : (
          <SectionCard title="每日精选" subtitle={`推荐日期：${dailyPick.date}`}>
            <EmptyState
              title="当前还没有可推荐的论文"
              description={dailyPick.analysis_message || "请先去更新中心抓取真实文献，系统会自动生成每日精选。"}
            />
          </SectionCard>
        )}
      </main>
    );
  } catch {
    return (
      <main className="workspace-page">
        <PageHeader title="每日精选" description="系统会从当前数据库中自动挑选今天最值得精读的一篇论文，并尽量先生成 AI 分析。" />
        <SectionCard title="每日精选" subtitle="暂时无法获取推荐结果">
          <EmptyState title="今日推荐暂时不可用" description="请确认后端服务已启动，并检查 AI 设置是否可用。" />
        </SectionCard>
      </main>
    );
  }
}
