"""Creator identity tests: account linking, public fields, ownership and legacy authors."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Author, Model, User
from app.db.session import SessionLocal
from app.main import app
from content_helpers import (
    ContentFakeEmailSender,
    create_creator_via_api,
    create_verified_content,
)

PUBLIC_CREATOR_KEYS = {
    "slug",
    "display_name",
    "biography",
    "profile_image_url",
    "website",
    "created_at",
    "updated_at",
}
PRIVATE_FIELDS = {"email", "user_id", "id", "sessions", "csrf_token", "password"}


def _user_id(db, email: str) -> int:
    value = db.scalar(select(User.id).where(User.email == email))
    assert value is not None
    return value


def _creator(db, slug: str) -> Author:
    creator = db.scalar(select(Author).where(Author.slug == slug))
    assert creator is not None
    return creator


def test_create_creator_returns_public_profile_only(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    response = create_creator_via_api(
        content_client,
        account["csrf_token"],
        display_name="Czech Maker",
        slug="czech-maker",
        biography="Building small robots and printing things.",
        profile_image_url="https://cdn.example.com/authors/czech-maker.jpg",
        website="https://czech-maker.example",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == PUBLIC_CREATOR_KEYS
    assert body["slug"] == "czech-maker"
    assert body["display_name"] == "Czech Maker"
    assert body["biography"] == "Building small robots and printing things."
    assert body["profile_image_url"] == "https://cdn.example.com/authors/czech-maker.jpg"
    assert body["website"].rstrip("/") == "https://czech-maker.example"
    assert body["created_at"] and body["updated_at"]
    for field in PRIVATE_FIELDS:
        assert field not in body

    with SessionLocal() as db:
        creator = _creator(db, "czech-maker")
        uid = _user_id(db, account["email"])
        assert creator.user_id == uid
        assert creator.description == body["biography"]
        assert creator.profile_image == body["profile_image_url"]
        assert creator.website == body["website"]
        assert db.get(User, uid).email == account["email"]


def test_creator_slug_is_generated_and_uniquified(
    content_client, content_fake_email: ContentFakeEmailSender
):
    first = create_verified_content(content_client, content_fake_email, name="First Maker")
    first_response = create_creator_via_api(
        content_client, first["csrf_token"], display_name="Česká makerska"
    )
    assert first_response.status_code == 201, first_response.text
    assert first_response.json()["slug"] == "ceska-makerska"

    with TestClient(app) as second_client:
        second = create_verified_content(
            second_client, content_fake_email, name="Second Maker"
        )
        second_response = create_creator_via_api(
            second_client, second["csrf_token"], display_name="Česká makerska"
        )
        assert second_response.status_code == 201, second_response.text
        assert second_response.json()["slug"] == "ceska-makerska-2"


def test_duplicate_creator_slug_is_conflict(
    content_client, content_fake_email: ContentFakeEmailSender
):
    first = create_verified_content(content_client, content_fake_email)
    assert create_creator_via_api(
        content_client, first["csrf_token"], display_name="First", slug="taken-slug"
    ).status_code == 201

    with TestClient(app) as second_client:
        second = create_verified_content(
            second_client, content_fake_email, name="Second"
        )
        response = create_creator_via_api(
            second_client, second["csrf_token"], display_name="Second", slug="taken-slug"
        )
        assert response.status_code == 409
        assert "slug" in response.json()["detail"].lower()


def test_one_creator_profile_per_account(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    assert create_creator_via_api(
        content_client, account["csrf_token"], display_name="First", slug="one-maker"
    ).status_code == 201
    response = create_creator_via_api(
        content_client, account["csrf_token"], display_name="Second", slug="second-maker"
    )
    assert response.status_code == 409


def test_public_and_me_creator_responses_have_no_private_fields(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    created = create_creator_via_api(
        content_client,
        account["csrf_token"],
        display_name="Privacy Maker",
        slug="privacy-maker",
        biography="Public biography",
    ).json()

    me = content_client.get("/api/creators/me")
    assert me.status_code == 200
    assert set(me.json()) == PUBLIC_CREATOR_KEYS
    assert me.json()["slug"] == created["slug"]

    public = content_client.get("/api/creators/privacy-maker")
    assert public.status_code == 200
    assert public.json() == created
    for field in PRIVATE_FIELDS:
        assert field not in public.json()


def test_update_own_creator_requires_csrf_and_updates_fields(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    created = create_creator_via_api(
        content_client,
        account["csrf_token"],
        display_name="Original Name",
        slug="original-maker",
        biography="Original bio",
        website="https://original.example",
    ).json()

    without_csrf = content_client.patch(
        "/api/creators/me", json={"display_name": "Hacked"}
    )
    assert without_csrf.status_code == 403

    updated = content_client.patch(
        "/api/creators/me",
        json={
            "display_name": "Updated Name",
            "biography": "Updated bio",
            "website": "https://updated.example",
            "profile_image_url": "https://cdn.example.com/new.jpg",
        },
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["display_name"] == "Updated Name"
    assert body["biography"] == "Updated bio"
    assert body["website"].rstrip("/") == "https://updated.example"
    assert body["profile_image_url"] == "https://cdn.example.com/new.jpg"
    assert body["slug"] == "original-maker"
    assert body["created_at"] == created["created_at"]

    with SessionLocal() as db:
        creator = _creator(db, "original-maker")
        assert creator.display_name == "Updated Name"
        assert creator.description == "Updated bio"
        assert creator.website == "https://updated.example/"
        assert creator.profile_image == "https://cdn.example.com/new.jpg"


def test_creator_update_rejects_slug_and_invalid_urls(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    create_creator_via_api(
        content_client,
        account["csrf_token"],
        display_name="Fixed Slug",
        slug="fixed-slug",
    )

    with_slug = content_client.patch(
        "/api/creators/me",
        json={"slug": "changed-slug"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert with_slug.status_code == 422

    invalid_url = content_client.patch(
        "/api/creators/me",
        json={"website": "not-a-url"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert invalid_url.status_code == 422

    with SessionLocal() as db:
        creator = _creator(db, "fixed-slug")
        assert creator.display_name == "Fixed Slug"


def test_cross_account_cannot_edit_or_read_another_creator_via_me(
    content_client, content_fake_email: ContentFakeEmailSender
):
    alice = create_verified_content(content_client, content_fake_email, name="Alice")
    assert create_creator_via_api(
        content_client,
        alice["csrf_token"],
        display_name="Alice Maker",
        slug="alice-maker",
        biography="Alice biography",
    ).status_code == 201

    with TestClient(app) as bob_client:
        bob = create_verified_content(
            bob_client, content_fake_email, name="Bob"
        )
        assert bob_client.get("/api/creators/me").status_code == 404
        response = bob_client.patch(
            "/api/creators/me",
            json={"display_name": "Bob Hacked", "biography": "hacked"},
            headers={"X-CSRF-Token": bob["csrf_token"]},
        )
        assert response.status_code == 404

        # There is no PATCH /creators/{slug} endpoint; a cross-account write
        # cannot be addressed by slug.
        assert bob_client.patch(
            "/api/creators/alice-maker",
            json={"display_name": "Bob Hacked"},
            headers={"X-CSRF-Token": bob["csrf_token"]},
        ).status_code == 405

    with SessionLocal() as db:
        creator = _creator(db, "alice-maker")
        assert creator.display_name == "Alice Maker"
        assert creator.description == "Alice biography"


def test_unauthenticated_creator_endpoints_require_a_session(
    content_client,
):
    assert content_client.post(
        "/api/creators",
        json={"display_name": "Anonymous", "slug": "anonymous"},
    ).status_code == 401
    assert content_client.get("/api/creators/me").status_code == 401
    assert content_client.patch(
        "/api/creators/me", json={"display_name": "Anonymous"}
    ).status_code == 401


def test_legacy_authors_and_model_references_still_work(
    content_client,
):
    models = content_client.get("/api/models")
    assert models.status_code == 200
    payload = models.json()
    assert payload["total"] == 4
    assert len(payload["models"]) == 4

    smart_lock = content_client.get("/api/models/smart-lock")
    assert smart_lock.status_code == 200
    smart_lock_body = smart_lock.json()
    assert smart_lock_body["author"] == "Proprietary"

    with SessionLocal() as db:
        author = db.scalar(select(Author).where(Author.display_name == "Proprietary"))
        assert author is not None
        assert author.slug is None
        assert author.user_id is None
        model = db.scalar(select(Model).where(Model.slug == "smart-lock"))
        assert model is not None and model.author_id == author.id

    # Legacy authors are model attributions without an account-linked profile.
    assert content_client.get("/api/creators/proprietary").status_code == 404


def test_creator_slug_is_normalised_and_rejects_invalid_values(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    response = create_creator_via_api(
        content_client,
        account["csrf_token"],
        display_name="Bad Slug!",
        slug="Bad Slug!",
    )
    assert response.status_code == 201, response.text
    assert response.json()["slug"] == "bad-slug"

    short = content_client.post(
        "/api/creators",
        json={"display_name": "Short", "slug": "ab"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert short.status_code == 422

    extra = content_client.post(
        "/api/creators",
        json={"display_name": "Extra", "owner_id": 1},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert extra.status_code == 422