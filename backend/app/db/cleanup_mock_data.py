from __future__ import annotations

from sqlalchemy import select

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models import Article, Journal
from app.services.journal_service import UTD24_JOURNAL_NAMES


def cleanup_mock_data() -> tuple[int, int]:
    init_db()

    with SessionLocal() as session:
        mock_articles = session.scalars(select(Article).where(Article.article_url.like("https://example.org/%"))).all()
        deleted_articles = len(mock_articles)
        for article in mock_articles:
            session.delete(article)

        session.flush()

        removable_journals = session.scalars(
            select(Journal).where(~Journal.name.in_(UTD24_JOURNAL_NAMES)).where(~Journal.articles.any())
        ).all()
        deleted_journals = len(removable_journals)
        for journal in removable_journals:
            session.delete(journal)

        session.commit()
        return deleted_articles, deleted_journals


if __name__ == "__main__":
    deleted_articles, deleted_journals = cleanup_mock_data()
    print(
        "Mock data cleanup completed. "
        f"Deleted articles: {deleted_articles}, deleted journals: {deleted_journals}."
    )
