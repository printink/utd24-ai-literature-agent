from __future__ import annotations

from sqlalchemy.orm import Session

from app.schemas.dashboard import DashboardHighlight, DashboardOverviewResponse, DashboardStat
from app.services.article_service import get_library_stats
from app.services.daily_pick_service import get_daily_pick


STAT_NOTES = {
    "journals_tracked": "UTD24 期刊列表中已经被工作台跟踪的期刊数量。",
    "papers_in_library": "当前已写入本地文献库的真实论文总数。",
    "new_this_week": "过去 7 天内新增或更新的论文数量。",
    "ai_analyses_generated": "已完成 AI 结构化分析的论文数量。",
}


def get_dashboard_overview(db: Session) -> DashboardOverviewResponse:
    stats = get_library_stats(db)
    daily_pick = get_daily_pick(db)
    highlight = _build_highlight(daily_pick)

    return DashboardOverviewResponse(
        stats=[
            DashboardStat(label="跟踪期刊", value=stats["journals_tracked"], note=STAT_NOTES["journals_tracked"]),
            DashboardStat(label="库内论文", value=stats["papers_in_library"], note=STAT_NOTES["papers_in_library"]),
            DashboardStat(label="本周新增", value=stats["new_this_week"], note=STAT_NOTES["new_this_week"]),
            DashboardStat(label="AI 分析", value=stats["ai_analyses_generated"], note=STAT_NOTES["ai_analyses_generated"]),
        ],
        highlight=highlight,
    )



def _build_highlight(daily_pick) -> DashboardHighlight | None:
    if daily_pick.article is None:
        return None

    article = daily_pick.article
    return DashboardHighlight(
        title=article.translated_title or article.title,
        journal=article.journal_name,
        journal_primary_field=article.journal_primary_field,
        journal_secondary_field=article.journal_secondary_field,
        year=article.year,
        volume=article.volume,
        issue=article.issue,
        abstract_preview=(article.ai_analysis.translated_abstract if article.ai_analysis else None) or article.abstract,
        reason=daily_pick.reason or "今日推荐已准备就绪。",
        primary_href=f"/articles/{article.article_id}",
    )
