from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Article, Journal
from app.services.scrapers import can_fetch_journal


@dataclass(frozen=True)
class UTD24JournalSeed:
    name: str
    primary_field: str
    secondary_field: str | None = None
    source_url: str | None = None


SHORT_NAME_OVERRIDES = {
    "The Accounting Review": "TAR",
    "Journal of Accounting and Economics": "JAE",
    "Journal of Accounting Research": "JAR",
    "Journal of Finance": "JF",
    "Journal of Financial Economics": "JFE",
    "The Review of Financial Studies": "RFS",
    "Information Systems Research": "ISR",
    "Informs Journal on Computing": "IJoC",
    "MIS Quarterly": "MISQ",
    "Journal of Consumer Research": "JCR",
    "Journal of Marketing": "JM",
    "Journal of Marketing Research": "JMR",
    "Marketing Science": "MKS",
    "Management Science": "MS",
    "Operations Research": "OR",
    "Journal of Operations Management": "JOM",
    "Manufacturing & Service Operations Management": "MSOM",
    "Production and Operations Management": "POM",
    "Academy of Management Journal": "AMJ",
    "Academy of Management Review": "AMR",
    "Administrative Science Quarterly": "ASQ",
    "Organization Science": "OS",
    "Journal of International Business Studies": "JIBS",
    "Strategic Management Journal": "SMJ",
}

STOP_WORDS = {"of", "and", "the", "on"}

UTD24_JOURNALS = [
    UTD24JournalSeed("The Accounting Review", "Accounting"),
    UTD24JournalSeed("Journal of Accounting and Economics", "Accounting"),
    UTD24JournalSeed("Journal of Accounting Research", "Accounting"),
    UTD24JournalSeed("Journal of Finance", "Finance"),
    UTD24JournalSeed("Journal of Financial Economics", "Finance"),
    UTD24JournalSeed("The Review of Financial Studies", "Finance"),
    UTD24JournalSeed("Information Systems Research", "Information Systems"),
    UTD24JournalSeed("Informs Journal on Computing", "Information Systems"),
    UTD24JournalSeed("MIS Quarterly", "Information Systems"),
    UTD24JournalSeed("Journal of Consumer Research", "Marketing"),
    UTD24JournalSeed("Journal of Marketing", "Marketing"),
    UTD24JournalSeed("Journal of Marketing Research", "Marketing"),
    UTD24JournalSeed("Marketing Science", "Marketing"),
    UTD24JournalSeed("Management Science", "Management", "Operations"),
    UTD24JournalSeed("Operations Research", "Management", "Operations"),
    UTD24JournalSeed("Journal of Operations Management", "Management", "Operations"),
    UTD24JournalSeed("Manufacturing & Service Operations Management", "Management", "Operations"),
    UTD24JournalSeed("Production and Operations Management", "Management", "Operations"),
    UTD24JournalSeed("Academy of Management Journal", "Management", "General"),
    UTD24JournalSeed("Academy of Management Review", "Management", "General"),
    UTD24JournalSeed("Administrative Science Quarterly", "Management", "General"),
    UTD24JournalSeed("Organization Science", "Management", "General"),
    UTD24JournalSeed("Journal of International Business Studies", "Management", "General"),
    UTD24JournalSeed("Strategic Management Journal", "Management", "General/Strategy"),
]

UTD24_JOURNAL_NAMES = [seed.name for seed in UTD24_JOURNALS]


def generate_short_name(name: str) -> str:
    override = SHORT_NAME_OVERRIDES.get(name)
    if override:
        return override

    tokens = [token for token in name.replace("&", " ").split() if token.lower() not in STOP_WORDS]
    return "".join(token[0].upper() for token in tokens)


def build_journal_payload(seed: UTD24JournalSeed) -> dict[str, str | None]:
    return {
        "name": seed.name,
        "short_name": generate_short_name(seed.name),
        "primary_field": seed.primary_field,
        "secondary_field": seed.secondary_field,
        "source_url": seed.source_url,
    }


def sync_journal_fields(journal: Journal, payload: dict[str, str | None]) -> bool:
    changed = False
    for field, value in payload.items():
        if getattr(journal, field) != value:
            setattr(journal, field, value)
            changed = True
    return changed


def init_utd24_journals_with_session(session: Session) -> tuple[int, int, int]:
    inserted = 0
    updated = 0

    for seed in UTD24_JOURNALS:
        payload = build_journal_payload(seed)
        journal = session.scalar(select(Journal).where(Journal.name == seed.name))

        if journal is None:
            session.add(Journal(**payload))
            inserted += 1
            continue

        if sync_journal_fields(journal, payload):
            updated += 1

    session.commit()
    total = (
        session.scalar(select(func.count()).select_from(Journal).where(Journal.name.in_(UTD24_JOURNAL_NAMES))) or 0
    )
    return inserted, updated, total


def list_journals_with_session(session: Session) -> list[dict[str, str | int | bool | None]]:
    article_count_subquery = (
        select(Article.journal_id, func.count(Article.id).label("article_count"))
        .group_by(Article.journal_id)
        .subquery()
    )

    rows = session.execute(
        select(
            Journal.id,
            Journal.name,
            Journal.short_name,
            Journal.primary_field,
            Journal.secondary_field,
            Journal.source_url,
            func.coalesce(article_count_subquery.c.article_count, 0),
        )
        .outerjoin(article_count_subquery, Journal.id == article_count_subquery.c.journal_id)
        .order_by(Journal.primary_field.asc().nulls_last(), Journal.name.asc())
    ).all()

    journals: list[dict[str, str | int | bool | None]] = []
    for row in rows:
        journals.append(
            {
                "id": row[0],
                "name": row[1],
                "short_name": row[2],
                "primary_field": row[3],
                "secondary_field": row[4],
                "source_url": row[5],
                "article_count": int(row[6] or 0),
                "scraper_available": can_fetch_journal(row[1]),
            }
        )

    journals.sort(key=lambda item: (not bool(item["scraper_available"]), str(item["primary_field"] or ""), str(item["name"])))
    return journals
