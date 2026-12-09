"""Helpers for creator/project API tests (shared by test modules)."""
from __future__ import annotations

import re
import uuid

from fastapi.testclient import TestClient

PASSWORD = "Correct-Horse-42-Battery!"
CSRF_HEADER = "X-CSRF-Token"


class ContentFakeEmailSender:
    def __init__(self) -> None:
        self.messages: list[object] = []

    def send(self, message: object) -> None:
        self.messages.append(message)


def unique_content_email(prefix: str = "maker") -> str:
    return f"{prefix}.{uuid.uuid4().hex}@example.com"


def token_from_message(message: object, path: str) -> str:
    text = getattr(message, "text")
    match = re.search(rf"{re.escape(path)}\?token=([A-Za-z0-9_\-]+)", text)
    assert match, text
    return match.group(1)


def create_verified_content(
    client: TestClient,
    sender: ContentFakeEmailSender,
    email: str | None = None,
    password: str = PASSWORD,
    name: str = "Test Maker",
) -> dict[str, str]:
    email = email or unique_content_email()
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "name": name},
    )
    assert response.status_code == 202, response.text
    token = token_from_message(sender.messages[-1], "/verify-email")
    verified = client.post("/api/auth/email/verify", json={"token": token})
    assert verified.status_code == 200, verified.text
    login_response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert login_response.status_code == 200, login_response.text
    return {
        "email": email,
        "password": password,
        "csrf_token": login_response.json()["csrf_token"],
    }


def content_headers(csrf_token: str) -> dict[str, str]:
    return {CSRF_HEADER: csrf_token}


def login_as(client: TestClient, account: dict[str, str]) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"email": account["email"], "password": account["password"]},
    )
    assert response.status_code == 200, response.text
    account["csrf_token"] = response.json()["csrf_token"]
    return account


def create_creator_via_api(
    client: TestClient,
    csrf_token: str,
    *,
    display_name: str,
    slug: str | None = None,
    biography: str | None = None,
    profile_image_url: str | None = None,
    website: str | None = None,
):
    payload: dict[str, object] = {"display_name": display_name}
    if slug is not None:
        payload["slug"] = slug
    if biography is not None:
        payload["biography"] = biography
    if profile_image_url is not None:
        payload["profile_image_url"] = profile_image_url
    if website is not None:
        payload["website"] = website
    return client.post(
        "/api/creators",
        json=payload,
        headers=content_headers(csrf_token),
    )


def create_project_via_api(
    client: TestClient,
    csrf_token: str,
    *,
    title: str,
    slug: str | None = None,
    summary: str | None = None,
    description: str | None = None,
    category_id: int | None = None,
    license_id: int | None = None,
):
    payload: dict[str, object] = {"title": title}
    if slug is not None:
        payload["slug"] = slug
    if summary is not None:
        payload["summary"] = summary
    if description is not None:
        payload["description"] = description
    if category_id is not None:
        payload["category_id"] = category_id
    if license_id is not None:
        payload["license_id"] = license_id
    return client.post(
        "/api/projects",
        json=payload,
        headers=content_headers(csrf_token),
    )