from __future__ import annotations

import logging
import threading
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.schemas.article import ArticleDetailResponse
from app.schemas.daily_pick import DailyPickResponse
from app.services.ai_analysis_service import AIAnalysisError, AISettingsError, generate_article_ai_analysis
from app.services.article_service import get_article_detail
from app.models import Article

logger = logging.getLogger("app.daily_pick")
_PENDING_ARTICLE_IDS: set[int] = set()
_PENDING_LOCK = threading.Lock()


def get_daily_pick(db: Session, *, current_date: date | None = None) -> DailyPickResponse:
    today = current_date or date.today()
    article_ids = db.scalars(select(Article.id).order_by(Article.year.desc(), Article.published_date.desc(), Article.id.desc())).all()
    if not article_ids:
        return DailyPickResponse(
            date=today,
            article=None,
            reason="\u5f53\u524d\u8fd8\u6ca1\u6709\u53ef\u7528\u7684\u6bcf\u65e5\u7cbe\u9009\u63a8\u8350\u3002",
            analysis_ready=False,
            analysis_message="\u8bf7\u5148\u5728\u66f4\u65b0\u4e2d\u5fc3\u6293\u53d6\u771f\u5b9e\u6587\u732e\uff0c\u7cfb\u7edf\u624d\u80fd\u751f\u6210\u4eca\u65e5\u63a8\u8350\u3002",
        )

    index = today.toordinal() % len(article_ids)
    article_id = article_ids[index]
    article = get_article_detail(db, article_id)

    if article.ai_analysis is not None:
        return DailyPickResponse(
            date=today,
            article=article,
            reason=_build_reason(article),
            analysis_ready=True,
            analysis_message="\u8fd9\u7bc7\u6bcf\u65e5\u7cbe\u9009\u5df2\u751f\u6210 AI \u5206\u6790\u3002",
        )

    trigger_message = _trigger_background_analysis(article_id)
    return DailyPickResponse(
        date=today,
        article=article,
        reason=_build_reason(article),
        analysis_ready=False,
        analysis_message=trigger_message,
    )



def _build_reason(article: ArticleDetailResponse) -> str:
    field_tokens = [article.journal_primary_field, article.journal_secondary_field]
    field_label = " / ".join(token for token in field_tokens if token) or "\u7814\u7a76\u5de5\u4f5c\u53f0"
    if article.ai_analysis and article.ai_analysis.research_question:
        return f"\u4eca\u65e5\u4f18\u5148\u63a8\u8350\u8fd9\u7bc7 {field_label} \u65b9\u5411\u7684\u8bba\u6587\uff0cAI \u5df2\u63d0\u70bc\u51fa\u6838\u5fc3\u7814\u7a76\u95ee\u9898\uff1a{article.ai_analysis.research_question}"
    return f"\u4eca\u65e5\u7cbe\u9009\u805a\u7126 {field_label} \u65b9\u5411\uff0c\u8fd9\u7bc7\u6765\u81ea {article.journal_name} \u7684\u8bba\u6587\u9002\u5408\u4f5c\u4e3a\u4eca\u5929\u7684\u4f18\u5148\u9605\u8bfb\u8d77\u70b9\u3002"



def _trigger_background_analysis(article_id: int) -> str:
    with _PENDING_LOCK:
        if article_id in _PENDING_ARTICLE_IDS:
            return "\u540e\u53f0\u6b63\u5728\u751f\u6210 AI \u5206\u6790\uff0c\u7a0d\u540e\u5237\u65b0\u9875\u9762\u5373\u53ef\u67e5\u770b\u3002"
        _PENDING_ARTICLE_IDS.add(article_id)

    worker = threading.Thread(target=_run_background_analysis, args=(article_id,), daemon=True)
    worker.start()
    return "\u5df2\u5728\u540e\u53f0\u542f\u52a8 AI \u5206\u6790\u751f\u6210\uff0c\u7a0d\u540e\u5237\u65b0\u5373\u53ef\u67e5\u770b\u3002"



def _run_background_analysis(article_id: int) -> None:
    try:
        with SessionLocal() as session:
            generate_article_ai_analysis(session, article_id)
            logger.info("Daily pick AI analysis completed for article_id=%s", article_id)
    except (AISettingsError, AIAnalysisError) as exc:
        logger.warning("Daily pick AI analysis failed for article_id=%s error=%s", article_id, exc)
    except Exception:
        logger.exception("Unexpected error while generating daily pick AI analysis for article_id=%s", article_id)
    finally:
        with _PENDING_LOCK:
            _PENDING_ARTICLE_IDS.discard(article_id)

