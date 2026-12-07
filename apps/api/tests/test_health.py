"""Health endpoint tests."""
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import get_db

client = TestClient(app)


def test_healthz_reports_healthy_when_database_is_reachable():
    response = client.get("/healthz")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "reachable"
    assert body["service"] == "FORMNEXA"


def test_healthz_returns_503_when_database_query_fails(monkeypatch):
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise RuntimeError("database unavailable")

    app.dependency_overrides[get_db] = lambda: BrokenSession()
    try:
        response = client.get("/healthz")
        assert response.status_code == 503
        assert response.json()["detail"] == "unhealthy"
    finally:
        app.dependency_overrides.clear()


def test_healthz_exposes_request_id_and_response_time():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.headers.get("x-request-id")
    assert response.headers.get("x-response-time-ms", "").isdigit()