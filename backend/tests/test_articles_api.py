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
    db_path = tmp_path / "test_articles.db"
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


def test_list_articles_returns_paginated_items(client: TestClient):
    response = client.get("/articles")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 6
    assert payload["page"] == 1
    assert payload["page_size"] == 10
    assert len(payload["items"]) == 6
    assert payload["items"][0]["article_id"] > 0
    assert len(payload["items"][0]["abstract_preview"]) <= 243
    assert "journal_primary_field" in payload["items"][0]
    assert "journal_secondary_field" in payload["items"][0]
    assert isinstance(payload["items"][0]["keywords"], list)
    assert "translated_title" in payload["items"][0]


def test_list_articles_filters_by_journal_and_year(client: TestClient):
    response = client.get("/articles", params={"journal": "MISQ", "year": 2025})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert len(payload["items"]) == 1
    assert payload["items"][0]["journal_name"] == "MIS Quarterly"
    assert payload["items"][0]["journal_primary_field"] == "Information Systems"
    assert payload["items"][0]["year"] == 2025
    assert payload["items"][0]["translated_title"] == "生成式 AI 副驾与知识工作者生产率：来自企业写作任务的证据"


def test_list_articles_filters_by_keyword(client: TestClient):
    response = client.get("/articles", params={"keyword": "coordination"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Digital Trace Signals for Early Detection of Team Coordination Breakdowns"


def test_list_articles_filters_by_research_field(client: TestClient):
    response = client.get("/articles", params={"research_field": "Information Systems"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 4
    assert all(
        item["journal_primary_field"] == "Information Systems" or item["journal_secondary_field"] == "Information Systems"
        for item in payload["items"]
    )


def test_list_articles_filters_by_completed_ai_analysis(client: TestClient):
    response = client.get("/articles", params={"has_ai_insights": 1})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["translated_title"] == "生成式 AI 副驾与知识工作者生产率：来自企业写作任务的证据"


def test_list_articles_supports_pagination(client: TestClient):
    response = client.get("/articles", params={"page": 2, "page_size": 2})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 6
    assert payload["page"] == 2
    assert payload["page_size"] == 2
    assert len(payload["items"]) == 2


def test_get_article_detail_returns_full_payload(client: TestClient):
    list_response = client.get("/articles", params={"journal": "MISQ", "year": 2025})
    article_id = list_response.json()["items"][0]["article_id"]

    response = client.get(f"/articles/{article_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["article_id"] == article_id
    assert payload["title"] == "Generative AI Copilots and Knowledge Worker Productivity: Evidence from Enterprise Writing Tasks"
    assert payload["translated_title"] == "生成式 AI 副驾与知识工作者生产率：来自企业写作任务的证据"
    assert payload["journal_name"] == "MIS Quarterly"
    assert payload["journal_primary_field"] == "Information Systems"
    assert payload["published_date"] == "2025-02-14"
    assert isinstance(payload["keywords"], list)
    assert payload["ai_analysis"] is not None
    assert payload["ai_analysis"]["research_method"] == "现场实验结合流程日志分析"
    assert payload["ai_analysis"]["confidence"] == 0.91


def test_get_article_detail_returns_404_for_missing_article(client: TestClient):
    response = client.get("/articles/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Article not found."}


def test_patch_article_updates_abstract_and_keywords(client: TestClient):
    response = client.patch(
        "/articles/1",
        json={"abstract": "Manual abstract override.", "keywords": ["manual", "metadata"]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["abstract"] == "Manual abstract override."
    assert payload["keywords"] == ["manual", "metadata"]


def test_delete_article_removes_record(client: TestClient):
    response = client.delete("/articles/1")

    assert response.status_code == 200
    assert response.json() == {"article_id": 1, "deleted": True}

    detail_response = client.get("/articles/1")
    assert detail_response.status_code == 404


def test_translate_title_endpoint_returns_title(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    def fake_translate_title(db, article_id: int):
        from app.schemas.article import ArticleTitleTranslationResponse
        return ArticleTitleTranslationResponse(article_id=article_id, translated_title="测试标题", analyzed_at=None)

    monkeypatch.setattr("app.api.routes.articles.translate_article_title", fake_translate_title)
    response = client.post("/articles/1/translate-title")

    assert response.status_code == 200
    assert response.json()["translated_title"] == "测试标题"


def test_generate_ai_analysis_returns_updated_payload(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    def fake_generate_analysis(db, article_id: int):
        return {
            "article_id": article_id,
            "title": "Generative AI Copilots and Knowledge Worker Productivity: Evidence from Enterprise Writing Tasks",
            "translated_title": "生成式 AI 标题",
            "authors": "Lena Hoffman; Michael Rivera; Jiawen Luo",
            "abstract": "Original abstract",
            "article_url": "https://example.org/article",
            "doi": "10.25300/MISQ/2025/18401",
            "journal_name": "MIS Quarterly",
            "journal_primary_field": "Information Systems",
            "journal_secondary_field": None,
            "year": 2025,
            "volume": "49",
            "issue": "1",
            "published_date": "2025-02-14",
            "keywords": [],
            "saved": False,
            "ai_analysis": {
                "translated_title": "生成式 AI 标题",
                "translated_abstract": "中文摘要",
                "research_question": "研究问题",
                "research_method": "研究方法",
                "key_variables": ["变量A"],
                "causal_relationships": ["A -> B"],
                "novelty_points": ["创新点"],
                "overall_evaluation": "总体评价",
                "confidence": 0.88,
            },
        }

    monkeypatch.setattr("app.api.routes.articles.generate_article_ai_analysis", fake_generate_analysis)
    response = client.post("/articles/1/ai-analysis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["translated_title"] == "生成式 AI 标题"
    assert payload["ai_analysis"]["translated_abstract"] == "中文摘要"
    assert payload["ai_analysis"]["novelty_points"] == ["创新点"]

