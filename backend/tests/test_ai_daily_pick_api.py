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
    db_path = tmp_path / "test_ai_daily_pick.db"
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



def test_ai_chat_route_returns_reply(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.api.routes.ai.chat_with_ai", lambda db, message: f"AI:{message}")

    response = client.post("/ai/chat", json={"message": "测试问题"})

    assert response.status_code == 200
    assert response.json() == {"reply": "AI:测试问题"}



def test_daily_pick_route_returns_article(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "app.services.daily_pick_service._trigger_background_analysis",
        lambda article_id: "已在后台启动 AI 分析生成，稍后刷新即可查看。",
    )

    response = client.get("/daily-picks/today")

    assert response.status_code == 200
    payload = response.json()
    assert payload["article"] is not None
    assert payload["reason"]
    assert "AI 分析" in payload["analysis_message"]
