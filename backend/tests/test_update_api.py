from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.db.seed_demo_data import seed_demo_data_with_session
from app.db.session import create_engine_for_url
from app.main import app
from app.models import Base


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_update.db"
    engine = create_engine_for_url(f"sqlite:///{db_path}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as session:
        seed_demo_data_with_session(session)

    def override_get_db():
        db: Session = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def build_scraped_articles() -> list[dict[str, object]]:
    return [
        {
            "journal_name": "MIS Quarterly",
            "title": "AI Governance Signals and Seller Adaptation on Enterprise Platforms",
            "authors": "Rui Chen; Monica Patel",
            "abstract": "This study examines how governance signals affect seller adaptation when enterprise platforms adjust ranking and visibility policies.",
            "article_url": "https://misq.umn.edu/ai-governance-signals-seller-adaptation.html",
            "doi": "10.25300/MISQ/2025/19001",
            "keywords": ["Platform Governance", "Enterprise Platforms", "Seller Adaptation"],
            "year": 2025,
            "volume": "49",
            "issue": "1",
            "published_date": "2025-03-01",
        },
        {
            "journal_name": "MIS Quarterly",
            "title": "Designing Human Verification Loops for Generative Analytics Systems",
            "authors": "Emily Foster; Jacob Lin",
            "abstract": "The paper studies how verification loops shape the effective use of generative analytics systems in complex organizational tasks.",
            "article_url": "https://misq.umn.edu/human-verification-loops-generative-analytics.html",
            "doi": "10.25300/MISQ/2025/19002",
            "keywords": ["Generative Analytics", "Human Verification", "Decision Support"],
            "year": 2025,
            "volume": "49",
            "issue": "1",
            "published_date": "2025-03-01",
        },
    ]


def test_update_journal_fetches_and_saves_articles(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    def fake_fetch_journal_issue(journal_name: str, year: int, volume: str | None, issue: str):
        assert journal_name == "MIS Quarterly"
        assert year == 2025
        assert issue == "1"
        return build_scraped_articles()

    monkeypatch.setattr("app.api.routes.update.fetch_journal_issue", fake_fetch_journal_issue)

    response = client.post(
        "/update/journal",
        json={"journal_name": "MIS Quarterly", "year": 2025, "issue": 1},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "journal_name": "MIS Quarterly",
        "total_fetched": 2,
        "new_inserted": 2,
        "updated": 0,
        "skipped": 0,
    }

    list_response = client.get("/articles", params={"journal": "MISQ", "year": 2025, "page_size": 20})
    assert list_response.status_code == 200
    list_payload = list_response.json()
    assert list_payload["total"] == 3
    titles = {item["title"] for item in list_payload["items"]}
    assert "AI Governance Signals and Seller Adaptation on Enterprise Platforms" in titles
    assert "Designing Human Verification Loops for Generative Analytics Systems" in titles

    inserted_article = next(
        item for item in list_payload["items"] if item["title"] == "AI Governance Signals and Seller Adaptation on Enterprise Platforms"
    )
    assert "Platform Governance" in inserted_article["keywords"]


def test_update_journal_updates_existing_article_metadata(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    updated_article = {
        "journal_name": "MIS Quarterly",
        "title": "Generative AI Copilots and Knowledge Worker Productivity: Evidence from Enterprise Writing Tasks",
        "authors": "Lena Hoffman; Michael Rivera; Jiawen Luo",
        "abstract": "Updated abstract from real scraper metadata.",
        "article_url": "https://example.org/misq/generative-ai-copilots-knowledge-worker-productivity",
        "doi": "10.25300/MISQ/2025/18401",
        "keywords": ["Generative AI", "Knowledge Work", "Productivity"],
        "year": 2025,
        "volume": "49",
        "issue": "1",
        "published_date": "2025-03-01",
    }
    monkeypatch.setattr("app.api.routes.update.fetch_journal_issue", lambda *args, **kwargs: [updated_article])

    response = client.post(
        "/update/journal",
        json={"journal_name": "MIS Quarterly", "year": 2025, "issue": 1},
    )

    assert response.status_code == 200
    assert response.json() == {
        "journal_name": "MIS Quarterly",
        "total_fetched": 1,
        "new_inserted": 0,
        "updated": 1,
        "skipped": 0,
    }

    detail_response = client.get("/articles/1")
    assert detail_response.status_code == 200
    assert detail_response.json()["abstract"] == "Updated abstract from real scraper metadata."
    assert detail_response.json()["published_date"] == "2025-03-01"
    assert "Generative AI" in detail_response.json()["keywords"]


def test_update_journal_skips_duplicates_on_repeat(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.api.routes.update.fetch_journal_issue", lambda *args, **kwargs: build_scraped_articles())

    first_response = client.post(
        "/update/journal",
        json={"journal_name": "MIS Quarterly", "year": 2025, "issue": 1},
    )
    second_response = client.post(
        "/update/journal",
        json={"journal_name": "MIS Quarterly", "year": 2025, "issue": 1},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.json()["new_inserted"] == 2
    assert second_response.json() == {
        "journal_name": "MIS Quarterly",
        "total_fetched": 2,
        "new_inserted": 0,
        "updated": 0,
        "skipped": 2,
    }


def test_update_journal_returns_400_for_unknown_scraper(client: TestClient):
    response = client.post(
        "/update/journal",
        json={"journal_name": "Unknown Journal", "year": 2025, "issue": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No fetch adapter registered for journal: Unknown Journal"


def test_clear_journal_issue_removes_selected_articles(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.api.routes.update.fetch_journal_issue", lambda *args, **kwargs: build_scraped_articles())
    client.post(
        "/update/journal",
        json={"journal_name": "MIS Quarterly", "year": 2025, "issue": 1},
    )

    clear_response = client.post(
        "/update/journal/clear",
        json={"journal_name": "MIS Quarterly", "year": 2025, "volume": "49", "issue": 1},
    )

    assert clear_response.status_code == 200
    assert clear_response.json()["deleted"] == 3

    list_response = client.get("/articles", params={"journal": "MISQ", "year": 2025, "page_size": 20})
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 0
