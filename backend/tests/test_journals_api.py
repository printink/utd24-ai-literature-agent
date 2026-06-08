from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.db.session import create_engine_for_url
from app.main import app
from app.models import Base, Journal
from app.services.journal_service import init_utd24_journals_with_session


def test_list_journals_returns_utd24_with_fetch_flags(tmp_path: Path):
    db_path = tmp_path / "test_journals.db"
    engine = create_engine_for_url(f"sqlite:///{db_path}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as session:
        init_utd24_journals_with_session(session)

    def override_get_db():
        db: Session = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        response = client.get("/journals")

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 24

    misq = next(item for item in payload["items"] if item["name"] == "MIS Quarterly")
    assert misq["scraper_available"] is True
    assert misq["primary_field"] == "Information Systems"

    isr = next(item for item in payload["items"] if item["name"] == "Information Systems Research")
    assert isr["scraper_available"] is True


def test_get_journal_issue_options_returns_grouped_choices(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "test_journal_options.db"
    engine = create_engine_for_url(f"sqlite:///{db_path}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as session:
        init_utd24_journals_with_session(session)
        misq_id = session.scalar(select(Journal.id).where(Journal.name == "MIS Quarterly"))

    def override_get_db():
        db: Session = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def fake_issue_options(_db: Session, *, journal_id: int, year: int | None = None):
        assert journal_id == misq_id
        return {
            "journal_id": misq_id,
            "journal_name": "MIS Quarterly",
            "short_name": "MISQ",
            "primary_field": "Information Systems",
            "secondary_field": None,
            "years": [2025, 2024],
            "selected_year": year or 2025,
            "volumes": [{"value": "49", "label": "Volume 49"}, {"value": "48", "label": "Volume 48"}],
            "selected_volume": "49",
            "issues": [{"value": "1", "label": "Issue 1"}, {"value": "2", "label": "Issue 2"}],
            "issues_by_volume": {
                "49": [{"value": "1", "label": "Issue 1"}, {"value": "2", "label": "Issue 2"}],
                "48": [{"value": "4", "label": "Issue 4"}],
            },
        }

    monkeypatch.setattr("app.api.routes.journals.get_journal_issue_options", fake_issue_options)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        response = client.get(f"/journals/{misq_id}/issue-options", params={"year": 2025})

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

    assert response.status_code == 200
    payload = response.json()
    assert payload["journal_name"] == "MIS Quarterly"
    assert payload["years"] == [2025, 2024]
    assert payload["selected_year"] == 2025
    assert payload["selected_volume"] == "49"
    assert payload["issues_by_volume"]["49"][0]["value"] == "1"
