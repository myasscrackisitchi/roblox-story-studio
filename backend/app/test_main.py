from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_generate_requires_api_token(monkeypatch):
    monkeypatch.setattr("app.main.REPLICATE_API_TOKEN", None)
    response = client.post(
        "/api/generate",
        json={"prompt": "A sunset over an ocean", "aspect_ratio": "16:9"},
    )
    assert response.status_code == 503
