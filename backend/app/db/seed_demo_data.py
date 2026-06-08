from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models import Article, ArticleAIAnalysis, Journal

DEMO_LIBRARY = [
    {
        "journal": {
            "name": "MIS Quarterly",
            "short_name": "MISQ",
            "primary_field": "Information Systems",
            "source_url": "https://misq.umn.edu/",
        },
        "articles": [
            {
                "title": "Generative AI Copilots and Knowledge Worker Productivity: Evidence from Enterprise Writing Tasks",
                "authors": "Lena Hoffman; Michael Rivera; Jiawen Luo",
                "abstract": "This study examines how generative AI copilots influence the productivity and revision quality of knowledge workers performing enterprise writing tasks. Using a field experiment across internal communication workflows, the paper shows that AI assistance improves drafting speed while shifting human effort toward verification and tone calibration.",
                "article_url": "https://example.org/misq/generative-ai-copilots-knowledge-worker-productivity",
                "doi": "10.25300/MISQ/2025/18401",
                "year": 2025,
                "volume": "49",
                "issue": "1",
                "published_date": date(2025, 2, 14),
                "ai_analysis": {
                    "translated_title": "生成式 AI 副驾与知识工作者生产率：来自企业写作任务的证据",
                    "translated_abstract": "本研究考察生成式 AI 副驾如何影响知识工作者在企业写作任务中的生产率与修订质量。",
                    "research_question": "生成式 AI 副驾如何改变企业写作任务中的生产率与工作重分配？",
                    "research_method": "现场实验结合流程日志分析",
                    "key_variables": '["AI副驾使用","写作速度","验证投入","语气校准"]',
                    "causal_relationships": '["AI副驾提升初稿生成速度","速度提升促使用户将时间转向验证与语气调整"]',
                    "novelty_points": '["企业写作任务情境","强调后续验证行为","将速度与质量纳入统一评价框架"]',
                    "overall_evaluation": "这篇论文问题重要、识别策略清晰，适合作为人机协作与AI生产率研究的代表性文献。",
                    "confidence": 0.91,
                },
            },
            {
                "title": "Platform Governance Under Algorithmic Ranking: A Multi-Method Study of Seller Adaptation",
                "authors": "Sofia Patel; Daniel Kim; Yuxin Chen",
                "abstract": "Drawing on interview and archival data from digital marketplaces, this article investigates how frequent changes in algorithmic ranking mechanisms alter seller behavior. The findings reveal that transparent governance signals reduce opportunistic adaptation and improve long-term platform participation.",
                "article_url": "https://example.org/misq/platform-governance-algorithmic-ranking",
                "doi": "10.25300/MISQ/2024/18372",
                "year": 2024,
                "volume": "48",
                "issue": "4",
                "published_date": date(2024, 11, 9),
            },
        ],
    },
    {
        "journal": {
            "name": "Information Systems Research",
            "short_name": "ISR",
            "primary_field": "Information Systems",
            "source_url": "https://pubsonline.informs.org/journal/isre",
        },
        "articles": [
            {
                "title": "Human-AI Collaboration in Online Service Recovery: Evidence from Conversational Support Logs",
                "authors": "Priya Natarajan; Ethan Brooks; Minseo Park",
                "abstract": "Using millions of customer support interactions, this paper studies when human agents should intervene in AI-mediated service recovery. The results indicate that hybrid escalation policies outperform both human-only and AI-only configurations on resolution quality and customer retention.",
                "article_url": "https://example.org/isr/human-ai-collaboration-service-recovery",
                "doi": "10.1287/isre.2025.1278",
                "year": 2025,
                "volume": "36",
                "issue": "2",
                "published_date": date(2025, 3, 5),
            },
            {
                "title": "Digital Trace Signals for Early Detection of Team Coordination Breakdowns",
                "authors": "Andrea Silva; Kevin Moore; Rui Zhang",
                "abstract": "This research develops a predictive framework for identifying coordination breakdowns in distributed teams using digital trace data from collaboration platforms. The proposed model improves early intervention decisions by combining temporal communication features with task handoff patterns.",
                "article_url": "https://example.org/isr/digital-trace-signals-team-coordination",
                "doi": "10.1287/isre.2024.1214",
                "year": 2024,
                "volume": "35",
                "issue": "3",
                "published_date": date(2024, 8, 21),
            },
        ],
    },
    {
        "journal": {
            "name": "Journal of Management Information Systems",
            "short_name": "JMIS",
            "primary_field": "Management Information Systems",
            "source_url": "https://www.tandfonline.com/journals/mmis20",
        },
        "articles": [
            {
                "title": "Trust Calibration in AI-Augmented Decision Support: The Role of Explanation Specificity",
                "authors": "Hannah Lee; Omar Farouk; Xinyi Wu",
                "abstract": "This article explores how explanation specificity shapes user trust calibration in AI-augmented decision support systems. Results from two experiments suggest that moderately specific explanations improve reliance quality, while overly detailed explanations can increase unwarranted confidence.",
                "article_url": "https://example.org/jmis/trust-calibration-ai-decision-support",
                "doi": "10.1080/07421222.2025.2103412",
                "year": 2025,
                "volume": "42",
                "issue": "1",
                "published_date": date(2025, 1, 30),
            },
            {
                "title": "Data Governance Capabilities and Responsible Analytics Adoption in Healthcare Networks",
                "authors": "Marcos Alvarez; Ting Huang; Emily Foster",
                "abstract": "Focusing on inter-organizational healthcare networks, the study investigates how data governance capabilities affect responsible analytics adoption. The evidence shows that governance maturity improves data sharing confidence, cross-unit accountability, and sustained analytics use.",
                "article_url": "https://example.org/jmis/data-governance-responsible-analytics-healthcare",
                "doi": "10.1080/07421222.2024.2091180",
                "year": 2024,
                "volume": "41",
                "issue": "4",
                "published_date": date(2024, 10, 16),
            },
        ],
    },
]


def get_or_create_journal(session: Session, payload: dict) -> tuple[Journal, bool]:
    existing = session.scalar(select(Journal).where(Journal.name == payload["name"]))
    if existing:
        return existing, False

    journal = Journal(**payload)
    session.add(journal)
    session.flush()
    return journal, True


def get_existing_article(session: Session, journal_id: int, payload: dict) -> Article | None:
    doi = payload.get("doi")
    if doi:
        existing_by_doi = session.scalar(select(Article).where(Article.doi == doi))
        if existing_by_doi:
            return existing_by_doi

    return session.scalar(
        select(Article).where(
            Article.journal_id == journal_id,
            Article.title == payload["title"],
        )
    )


def sync_ai_analysis(session: Session, article: Article, payload: dict | None) -> None:
    if not payload:
        return

    if article.ai_analysis is None:
        article.ai_analysis = ArticleAIAnalysis(**payload)
        session.add(article.ai_analysis)
        return

    for field, value in payload.items():
        setattr(article.ai_analysis, field, value)


def seed_demo_data_with_session(session: Session) -> tuple[int, int]:
    inserted_journals = 0
    inserted_articles = 0

    for bundle in DEMO_LIBRARY:
        journal, created = get_or_create_journal(session, bundle["journal"])
        if created:
            inserted_journals += 1

        for raw_article_payload in bundle["articles"]:
            article_payload = dict(raw_article_payload)
            ai_analysis_payload = article_payload.pop("ai_analysis", None)
            article = get_existing_article(session, journal.id, article_payload)

            if article is None:
                article = Article(journal_id=journal.id, **article_payload)
                session.add(article)
                session.flush()
                inserted_articles += 1

            sync_ai_analysis(session, article, ai_analysis_payload)

    session.commit()
    return inserted_journals, inserted_articles


def seed_demo_data() -> tuple[int, int, int, int]:
    init_db()

    with SessionLocal() as session:
        inserted_journals, inserted_articles = seed_demo_data_with_session(session)
        total_journals = session.scalar(select(func.count()).select_from(Journal)) or 0
        total_articles = session.scalar(select(func.count()).select_from(Article)) or 0

    return inserted_journals, inserted_articles, total_journals, total_articles


if __name__ == "__main__":
    inserted_journals, inserted_articles, total_journals, total_articles = seed_demo_data()
    print(
        "Demo data seeded successfully. "
        f"Inserted journals: {inserted_journals}, inserted articles: {inserted_articles}. "
        f"Current totals -> journals: {total_journals}, articles: {total_articles}."
    )
