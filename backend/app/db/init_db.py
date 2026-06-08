from sqlalchemy import inspect, text

from app.db.session import engine
from app.models import Base


def ensure_journal_schema() -> None:
    inspector = inspect(engine)
    if "journals" not in inspector.get_table_names():
        return

    journal_columns = {column["name"] for column in inspector.get_columns("journals")}
    statements: list[str] = []
    if "secondary_field" not in journal_columns:
        statements.append("ALTER TABLE journals ADD COLUMN secondary_field VARCHAR(255)")
    if "remote_latest_year" not in journal_columns:
        statements.append("ALTER TABLE journals ADD COLUMN remote_latest_year INTEGER")
    if "remote_latest_volume" not in journal_columns:
        statements.append("ALTER TABLE journals ADD COLUMN remote_latest_volume VARCHAR(100)")
    if "remote_latest_issue" not in journal_columns:
        statements.append("ALTER TABLE journals ADD COLUMN remote_latest_issue VARCHAR(100)")
    if "remote_latest_checked_at" not in journal_columns:
        statements.append("ALTER TABLE journals ADD COLUMN remote_latest_checked_at DATETIME")

    if statements:
        with engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))


def ensure_article_schema() -> None:
    inspector = inspect(engine)
    if "articles" not in inspector.get_table_names():
        return

    article_columns = {column["name"] for column in inspector.get_columns("articles")}
    statements: list[str] = []
    if "keywords" not in article_columns:
        statements.append("ALTER TABLE articles ADD COLUMN keywords TEXT")
    if "saved" not in article_columns:
        statements.append("ALTER TABLE articles ADD COLUMN saved BOOLEAN NOT NULL DEFAULT 0")

    if statements:
        with engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))


def ensure_article_ai_analysis_schema() -> None:
    inspector = inspect(engine)
    if "article_ai_analyses" not in inspector.get_table_names():
        return

    ai_columns = {column["name"] for column in inspector.get_columns("article_ai_analyses")}
    statements: list[str] = []
    for column_name in (
        "translated_title",
        "translated_abstract",
        "research_method",
        "key_variables",
        "causal_relationships",
        "overall_evaluation",
    ):
        if column_name not in ai_columns:
            statements.append(f"ALTER TABLE article_ai_analyses ADD COLUMN {column_name} TEXT")

    legacy_columns = (
        "fine_grained_tags",
        "broader_field",
        "research_type",
        "methods",
        "core_finding",
        "theoretical_contribution",
        "practical_implication",
    )
    for column_name in legacy_columns:
        if column_name not in ai_columns:
            statements.append(f"ALTER TABLE article_ai_analyses ADD COLUMN {column_name} TEXT")

    if "confidence" not in ai_columns:
        statements.append("ALTER TABLE article_ai_analyses ADD COLUMN confidence FLOAT")
    if "analyzed_at" not in ai_columns:
        statements.append("ALTER TABLE article_ai_analyses ADD COLUMN analyzed_at DATETIME")

    if statements:
        with engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_journal_schema()
    ensure_article_schema()
    ensure_article_ai_analysis_schema()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
