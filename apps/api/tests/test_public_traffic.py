import asyncio

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.public_traffic import PublicTraffic
from app.main import app
from app.services.rate_limit import rate_limiter


@pytest.fixture(autouse=True)
def reset_limits():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


def test_read_budgets_and_headers(monkeypatch):
    monkeypatch.setattr(settings, "catalog_per_minute", 1)
    monkeypatch.setattr(settings, "media_per_minute", 1)
    with TestClient(app) as client:
        first = client.get("/api/models")
        assert first.status_code == 200
        assert first.headers["x-frame-options"] == "DENY"
        assert first.headers["referrer-policy"] == "no-referrer"
        assert first.headers["x-content-type-options"] == "nosniff"
        assert "frame-ancestors 'none'" in first.headers["content-security-policy"]
        blocked = client.get("/api/projects", headers={"X-Forwarded-For": "192.0.2.1"})
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) > 0
        media = client.get("/api/assets/999999/download")
        assert media.status_code == 404
        assert client.get("/api/assets/999999/preview").status_code == 429
        assert client.get("/api/auth/session").status_code == 200
        for response in (first, blocked, media):
            assert "no-store" in response.headers["cache-control"]


@pytest.mark.asyncio
async def test_stream_slot_released_after_cancellation(monkeypatch):
    monkeypatch.setattr(settings, "concurrent_media", 1)
    started = asyncio.Event()
    statuses = []

    async def app_under_test(scope, receive, send):
        started.set()
        await asyncio.Event().wait()

    async def send(message):
        if "status" in message:
            statuses.append(message["status"])

    guard = PublicTraffic(app_under_test)
    scope = dict(type="http", path="/api/assets/1/download", method="GET", client=("peer", 1))
    task = asyncio.create_task(guard(scope, None, send))
    await started.wait()
    await guard(scope, None, send)
    assert statuses == [429]
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert not guard.active
