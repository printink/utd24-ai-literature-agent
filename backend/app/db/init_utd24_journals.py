from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.services.journal_service import init_utd24_journals_with_session


def init_utd24_journals() -> tuple[int, int, int]:
    init_db()

    with SessionLocal() as session:
        return init_utd24_journals_with_session(session)


if __name__ == "__main__":
    inserted, updated, total = init_utd24_journals()
    print(
        "UTD24 journals initialized successfully. "
        f"Inserted: {inserted}, updated: {updated}, total journals: {total}."
    )
