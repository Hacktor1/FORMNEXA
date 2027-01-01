from sqlalchemy import select
import pytest

from app.db.models import ContentReport
from app.db.session import SessionLocal
from app.services.moderation import resolve
from content_helpers import create_verified_content, content_headers
from test_malware_scanning import _project, _publish_public_project


def test_private_report_queue(content_client, content_fake_email):
    c = content_client
    data = dict(kind="model", slug="smart-lock", reason="spam", details="Review")
    assert c.post("/api/reports", json=data).status_code == 401
    user = create_verified_content(c, content_fake_email)
    headers = content_headers(user["csrf_token"])
    assert c.post("/api/reports", json=data).status_code == 403
    assert c.get("/api/reports").status_code == 405
    for _ in range(2):
        response = c.post("/api/reports", json=data, headers=headers)
        assert response.status_code == 202
        assert response.json() == {"accepted": True}
    with SessionLocal.begin() as db:
        report = db.scalars(select(ContentReport)).one()
        resolve(db, report.id, "dismissed", "test")
        with pytest.raises(ValueError):
            resolve(db, report.id, "unpublished", "test")
    assert c.get("/api/models/smart-lock").status_code == 200


def test_project_report(content_client, content_fake_email):
    c = content_client
    account = _project(c, content_fake_email, slug="review-me", title="Review me")
    data = dict(kind="project", slug="review-me", reason="unsafe")
    headers = content_headers(account["csrf_token"])
    assert c.post("/api/reports", json=data, headers=headers).status_code == 404
    _publish_public_project(c, account, "review-me")
    assert c.post("/api/reports", json=data, headers=headers).status_code == 202
    assert c.get("/api/projects/review-me").status_code == 200
    with SessionLocal.begin() as db:
        resolve(db, db.scalars(select(ContentReport)).one().id, "unpublished", "test")
    assert c.get("/api/projects/review-me").status_code == 404


def test_reports_rate_and_validation(content_client, content_fake_email):
    user = create_verified_content(content_client, content_fake_email)
    headers = content_headers(user["csrf_token"])
    payload = dict(kind="model", slug="smart-lock", reason="spam")
    def submit(**extra):
        return content_client.post("/api/reports", json={**payload, **extra}, headers=headers)
    assert submit(details="x" * 1001).status_code == 422
    assert submit(status="dismissed").status_code == 422
    for _ in range(10):
        assert submit().status_code == 202
    denied = submit()
    assert denied.status_code == 429
    assert int(denied.headers["retry-after"]) > 0


def test_private_receipts_and_moderator_filters(content_client, content_fake_email):
    from app.services.moderation import queue
    c = content_client
    url = "/api/reports/me"
    assert c.get(url).status_code == 401
    user = create_verified_content(c, content_fake_email)
    data = dict(kind="model", slug="smart-lock", reason="rights", details="confidential")
    c.post("/api/reports", json=data, headers=content_headers(user["csrf_token"])).raise_for_status()
    response = c.get(url)
    assert "no-store" in response.headers["cache-control"]
    receipt, = response.json()["items"]
    assert receipt["status"] == "open" and "confidential" not in response.text
    with SessionLocal.begin() as db:
        row, = queue(db, kind="model", reason="rights")
        assert not list(queue(db, reason="spam"))
        assert not list(queue(db, after=row["id"]))
        resolve(db, row["id"], "dismissed", "operator")
        assert list(queue(db, status="dismissed"))[0]["reviewer"] == "operator"
    assert c.get(url).json()["items"][0]["status"] == "dismissed"
    assert "operator" not in c.get(url).text
    c.cookies.clear()
    create_verified_content(c, content_fake_email)
    assert c.get(url).json()["items"] == []
