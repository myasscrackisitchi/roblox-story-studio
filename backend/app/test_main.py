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


def test_chat_requires_api_key(monkeypatch):
    monkeypatch.setattr("app.main.OPENAI_API_KEY", None)
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert response.status_code == 503


def test_chat_returns_assistant_reply(monkeypatch):
    monkeypatch.setattr("app.main.OPENAI_API_KEY", "test-key")

    class MockResponse:
        status_code = 200
        text = ""

        @staticmethod
        def json():
            return {"choices": [{"message": {"content": "Hi there!"}}]}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, headers, json):
            assert url == "https://api.openai.com/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-key"
            assert json["model"] == "gpt-4o-mini"
            return MockResponse()

    monkeypatch.setattr("app.main.httpx.AsyncClient", lambda timeout: MockClient())
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert response.status_code == 200
    assert response.json() == {"reply": "Hi there!"}


def test_chat_rejects_assistant_as_last_message():
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "assistant", "content": "Hello"}]},
    )
    assert response.status_code == 422
