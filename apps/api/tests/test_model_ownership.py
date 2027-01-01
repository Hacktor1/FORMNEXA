"""PHASE 1.8A ownership, lifecycle and public-visibility tests."""
from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update

from app.db.models import Category, Model, ModelFile
from app.db.session import SessionLocal
from content_helpers import (
    ContentFakeEmailSender,
    create_creator_via_api,
    create_verified_content,
    content_headers,
    login_as,
)


def _maker(
    client: TestClient,
    sender: ContentFakeEmailSender,
    *,
    slug: str,
    display_name: str,
) -> dict[str, str]:
    account = create_verified_content(client, sender, name=display_name)
    response = create_creator_via_api(
        client,
        account["csrf_token"],
        display_name=display_name,
        slug=slug,
    )
    assert response.status_code == 201, response.text
    return account


def _create_model(
    client: TestClient,
    account: dict[str, str],
    *,
    title: str,
    slug: str | None = None,
    description: str | None = "A test model description.",
    category_id: int | None = None,
    license_id: int | None = None,
):
    payload: dict[str, object] = {"title": title}
    if slug is not None:
        payload["slug"] = slug
    if description is not None:
        payload["description"] = description
    if category_id is not None:
        payload["category_id"] = category_id
    if license_id is not None:
        payload["license_id"] = license_id
    return client.post(
        "/api/models/me",
        json=payload,
        headers=content_headers(account["csrf_token"]),
    )


def _set_state(slug: str, *, status: str, visibility: str) -> None:
    """Seed the post-publish state for visibility tests.

    PHASE 1.8A intentionally has no upload endpoint, so a model cannot be
    published through the API yet.  These tests exercise the public state
    predicate directly; the API's publish endpoint remains fail-closed until
    PHASE 1.8B provides a valid primary file.
    """
    with SessionLocal() as db:
        db.execute(
            update(Model)
            .where(Model.slug == slug)
            .values(status=status, visibility=visibility)
        )
        db.commit()


def _attach_primary_file(model_id: int) -> None:
    """Attach an owner-only file row with internal storage/checksum metadata."""
    with SessionLocal() as db:
        next_id = (db.scalar(select(func.max(ModelFile.id))) or 0) + 1
        db.add(
            ModelFile(
                id=next_id,
                model_id=model_id,
                filename="part.glb",
                format="glb",
                size=1024,
                storage_path="private/owner/part.glb",
                storage_key="ab/" + "a" * 32 + ".glb",
                checksum="a" * 64,
                mime_type="model/gltf-binary",
                purpose="primary",
                is_current=True,
                superseded_at=None,
                # Unit fixture: the old row predates the scan pipeline, so
                # mark it explicitly as already rescanned and approved.
                # New uploads must never receive clean from a migration.
                scan_state="clean",
                storage_root="approved",
                scan_id="test-rescan",
                scan_engine="test",
                scan_version="test",
                scan_result="ok",
                scan_completed_at=__import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ),
            )
        )
        db.commit()


@pytest.fixture(autouse=True)
def clean_owned_models():
    with SessionLocal() as db:
        # Remove files orphaned by prior test runs so hardcoded fixture ids
        # (such as id=1) do not leak between tests.
        db.execute(
            delete(ModelFile).where(
                ~ModelFile.model_id.in_(select(Model.id))
            )
        )
        owned_ids = select(Model.id).where(Model.owner_user_id.is_not(None))
        db.execute(delete(ModelFile).where(ModelFile.model_id.in_(owned_ids)))
        db.execute(delete(Model).where(Model.owner_user_id.is_not(None)))
        db.commit()
    yield
    with SessionLocal() as db:
        db.execute(
            delete(ModelFile).where(
                ~ModelFile.model_id.in_(select(Model.id))
            )
        )
        owned_ids = select(Model.id).where(Model.owner_user_id.is_not(None))
        db.execute(delete(ModelFile).where(ModelFile.model_id.in_(owned_ids)))
        db.execute(delete(Model).where(Model.owner_user_id.is_not(None)))
        db.commit()


def test_anonymous_model_mutations_are_rejected(content_client):
    assert content_client.post("/api/models/me", json={"title": "Anonymous"}).status_code == 401
    assert content_client.get("/api/models/me").status_code == 401
    assert (
        content_client.patch("/api/models/me/some-model", json={"title": "X"}).status_code
        == 401
    )
    assert (
        content_client.post("/api/models/me/some-model/publish").status_code == 401
    )
    assert (
        content_client.post("/api/models/me/some-model/unpublish").status_code == 401
    )
    assert content_client.delete("/api/models/me/some-model").status_code == 401


def test_create_requires_creator_profile(content_client, content_fake_email):
    account = create_verified_content(content_client, content_fake_email)
    response = _create_model(content_client, account, title="No Creator", slug="no-creator")
    assert response.status_code == 409
    assert "creator" in response.json()["detail"].lower()


def test_creator_can_create_list_read_and_update_own_model(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="alice-maker",
        display_name="Alice Maker",
    )
    created = _create_model(
        content_client,
        account,
        title="Alice Widget",
        slug="alice-widget",
        description="Alice description",
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["slug"] == "alice-widget"
    assert body["title"] == "Alice Widget"
    assert body["description"] == "Alice description"
    assert body["status"] == "draft"
    assert body["visibility"] == "private"
    assert body["author"] == "Alice Maker"
    assert body["author_slug"] == "alice-maker"
    for field in ("owner_user_id", "owner", "storage_path", "checksum"):
        assert field not in body

    listed = content_client.get("/api/models/me")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert [item["slug"] for item in listed.json()["models"]] == ["alice-widget"]

    own = content_client.get("/api/models/me/alice-widget")
    assert own.status_code == 200
    assert own.json()["status"] == "draft"
    assert own.json()["visibility"] == "private"

    patched = content_client.patch(
        "/api/models/me/alice-widget",
        json={"title": "Alice Widget v2", "description": "Updated description"},
        headers=content_headers(account["csrf_token"]),
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["title"] == "Alice Widget v2"
    assert patched.json()["description"] == "Updated description"
    assert patched.json()["status"] == "draft"
    assert patched.json()["visibility"] == "private"


def _license_catalog(content_client: TestClient) -> dict[str, dict[str, Any]]:
    response = content_client.get("/api/projects/catalog")
    assert response.status_code == 200, response.text
    return {
        item["name"]: item
        for item in response.json()["licenses"]
    }


def test_license_is_returned_on_create_list_and_read(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="license-maker",
        display_name="License Maker",
    )
    licenses = _license_catalog(content_client)
    license_item = licenses["CC BY 4.0"]
    expected_license = {
        "name": "CC BY 4.0",
        "commercial_use": license_item["commercial_use"],
        "modification_allowed": license_item["modification_allowed"],
        "attribution_required": license_item["attribution_required"],
        "source_url": license_item["source_url"],
    }

    created = _create_model(
        content_client,
        account,
        title="Licensed Model",
        slug="licensed-model",
        license_id=license_item["id"],
    )
    assert created.status_code == 201, created.text
    assert created.json()["license"] == expected_license

    listed = content_client.get("/api/models/me")
    assert listed.status_code == 200
    listed_item = listed.json()["models"][0]
    assert listed_item["slug"] == "licensed-model"
    assert listed_item["license"] == expected_license

    own = content_client.get("/api/models/me/licensed-model")
    assert own.status_code == 200
    assert own.json()["license"] == expected_license


def test_license_can_be_updated_and_reflected_in_list_and_detail(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="license-update-maker",
        display_name="License Update Maker",
    )
    licenses = _license_catalog(content_client)
    initial_license = licenses["CC BY 4.0"]
    updated_license = licenses["CC BY-SA 4.0"]

    created = _create_model(
        content_client,
        account,
        title="Licensed Model",
        slug="licensed-model-update",
        license_id=initial_license["id"],
    )
    assert created.status_code == 201, created.text
    assert created.json()["license"]["name"] == "CC BY 4.0"

    patched = content_client.patch(
        "/api/models/me/licensed-model-update",
        json={"license_id": updated_license["id"]},
        headers=content_headers(account["csrf_token"]),
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["license"]["name"] == "CC BY-SA 4.0"
    assert patched.json()["license"]["commercial_use"] == updated_license[
        "commercial_use"
    ]
    assert patched.json()["license"]["modification_allowed"] == updated_license[
        "modification_allowed"
    ]
    assert patched.json()["license"]["attribution_required"] == updated_license[
        "attribution_required"
    ]
    assert patched.json()["license"]["source_url"] == updated_license["source_url"]

    own = content_client.get("/api/models/me/licensed-model-update")
    assert own.status_code == 200
    assert own.json()["license"]["name"] == "CC BY-SA 4.0"

    listed = content_client.get("/api/models/me")
    assert listed.status_code == 200
    listed_item = listed.json()["models"][0]
    assert listed_item["slug"] == "licensed-model-update"
    assert listed_item["license"]["name"] == "CC BY-SA 4.0"


def test_category_can_be_updated_and_reflected_in_list_and_detail(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="category-update-maker",
        display_name="Category Update Maker",
    )
    catalog = content_client.get("/api/projects/catalog")
    assert catalog.status_code == 200, catalog.text
    categories = catalog.json()["categories"]
    assert len(categories) >= 2
    initial_category = categories[0]
    updated_category = categories[1]

    created = _create_model(
        content_client,
        account,
        title="Categorized Model",
        slug="categorized-model",
        category_id=initial_category["id"],
    )
    assert created.status_code == 201, created.text
    assert created.json()["category"] == initial_category["slug"]

    patched = content_client.patch(
        "/api/models/me/categorized-model",
        json={"category_id": updated_category["id"]},
        headers=content_headers(account["csrf_token"]),
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["category"] == updated_category["slug"]

    own = content_client.get("/api/models/me/categorized-model")
    assert own.status_code == 200
    assert own.json()["category"] == updated_category["slug"]

    listed = content_client.get("/api/models/me")
    assert listed.status_code == 200
    listed_item = listed.json()["models"][0]
    assert listed_item["slug"] == "categorized-model"
    assert listed_item["category"] == updated_category["slug"]


def test_owner_list_filters_by_query_and_category(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="filter-maker",
        display_name="Filter Maker",
    )
    assert _create_model(
        content_client,
        account,
        title="Filtered Widget",
        slug="filtered-widget",
    ).status_code == 201
    assert _create_model(
        content_client,
        account,
        title="Other Widget",
        slug="other-widget",
    ).status_code == 201

    with SessionLocal() as db:
        category = db.scalar(select(Category).order_by(Category.id).limit(1))
        assert category is not None
        db.execute(
            update(Model)
            .where(Model.slug == "filtered-widget")
            .values(category_id=category.id)
        )
        db.commit()
        category_slug = category.slug

    filtered = content_client.get("/api/models/me", params={"q": "Filtered"})
    assert filtered.status_code == 200
    assert [item["slug"] for item in filtered.json()["models"]] == ["filtered-widget"]

    by_category = content_client.get(
        "/api/models/me", params={"category": category_slug}
    )
    assert by_category.status_code == 200
    assert [item["slug"] for item in by_category.json()["models"]] == [
        "filtered-widget"
    ]
    assert by_category.json()["category"] == category_slug

    drafts = content_client.get("/api/models/me", params={"status": "draft"})
    assert drafts.status_code == 200
    assert {item["slug"] for item in drafts.json()["models"]} == {
        "filtered-widget",
        "other-widget",
    }

    privates = content_client.get("/api/models/me", params={"visibility": "private"})
    assert privates.status_code == 200
    assert {item["slug"] for item in privates.json()["models"]} == {
        "filtered-widget",
        "other-widget",
    }

    published = content_client.get("/api/models/me", params={"status": "published"})
    assert published.status_code == 200
    assert published.json()["total"] == 0

    public = content_client.get("/api/models/me", params={"visibility": "public"})
    assert public.status_code == 200
    assert public.json()["total"] == 0

    missing_category = content_client.get(
        "/api/models/me", params={"category": "does-not-exist"}
    )
    assert missing_category.status_code == 200
    assert missing_category.json()["total"] == 0


def test_duplicate_slug_returns_conflict(content_client, content_fake_email):
    account = _maker(
        content_client,
        content_fake_email,
        slug="duplicate-slug-maker",
        display_name="Duplicate Slug Maker",
    )
    first = _create_model(
        content_client,
        account,
        title="First Duplicate",
        slug="duplicate-slug",
    )
    assert first.status_code == 201, first.text

    second = _create_model(
        content_client,
        account,
        title="Second Duplicate",
        slug="duplicate-slug",
    )
    assert second.status_code == 409, second.text
    assert "slug" in second.json()["detail"].lower()

    own = content_client.get("/api/models/me/duplicate-slug")
    assert own.status_code == 200
    assert own.json()["title"] == "First Duplicate"


def test_cross_owner_access_returns_404(content_client, content_fake_email):
    alice = _maker(
        content_client, content_fake_email, slug="alice-cross", display_name="Alice Cross"
    )
    bob = _maker(
        content_client, content_fake_email, slug="bob-cross", display_name="Bob Cross"
    )
    login_as(content_client, alice)
    created = _create_model(
        content_client, alice, title="Alice Private", slug="alice-private"
    )
    assert created.status_code == 201, created.text

    login_as(content_client, bob)
    assert content_client.get("/api/models/me/alice-private").status_code == 404
    assert (
        content_client.patch(
            "/api/models/me/alice-private",
            json={"title": "Hijacked"},
            headers=content_headers(bob["csrf_token"]),
        ).status_code
        == 404
    )
    assert (
        content_client.delete(
            "/api/models/me/alice-private",
            headers=content_headers(bob["csrf_token"]),
        ).status_code
        == 404
    )
    assert (
        content_client.post(
            "/api/models/me/alice-private/publish",
            headers=content_headers(bob["csrf_token"]),
        ).status_code
        == 404
    )
    assert (
        content_client.post(
            "/api/models/me/alice-private/unpublish",
            headers=content_headers(bob["csrf_token"]),
        ).status_code
        == 404
    )
    assert content_client.get("/api/models/me").json()["total"] == 0

    # Alice's model is still intact and still private.
    login_as(content_client, alice)
    own = content_client.get("/api/models/me/alice-private")
    assert own.status_code == 200
    assert own.json()["title"] == "Alice Private"


def test_forged_owner_fields_are_rejected(content_client, content_fake_email):
    account = _maker(
        content_client, content_fake_email, slug="forge-maker", display_name="Forge Maker"
    )
    for field in ("owner_user_id", "owner_id", "creator_id", "user_id"):
        response = content_client.post(
            "/api/models/me",
            json={
                "title": "Forged",
                "slug": f"forged-{field}",
                field: 999999,
            },
            headers=content_headers(account["csrf_token"]),
        )
        assert response.status_code == 422, (field, response.text)

    created = _create_model(
        content_client, account, title="Forged Update", slug="forged-update"
    )
    assert created.status_code == 201, created.text
    response = content_client.patch(
        "/api/models/me/forged-update",
        json={"title": "Still Mine", "owner_user_id": 1, "status": "published"},
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 422


def test_draft_private_never_leaks_through_public_api(
    content_client, content_fake_email
):
    account = _maker(
        content_client, content_fake_email, slug="draft-maker", display_name="Draft Maker"
    )
    created = _create_model(
        content_client, account, title="Secret Draft", slug="secret-draft"
    )
    assert created.status_code == 201, created.text

    public_list = content_client.get("/api/models", params={"q": "secret-draft"})
    assert public_list.status_code == 200
    assert public_list.json()["total"] == 0
    assert public_list.json()["models"] == []
    assert content_client.get("/api/models/secret-draft").status_code == 404

    owner_list = content_client.get("/api/models/me")
    assert owner_list.json()["total"] == 1
    assert owner_list.json()["models"][0]["slug"] == "secret-draft"


def test_published_public_appears_in_public_api(
    content_client, content_fake_email
):
    account = _maker(
        content_client, content_fake_email, slug="public-maker", display_name="Public Maker"
    )
    created = _create_model(
        content_client, account, title="Public Model", slug="public-model"
    )
    assert created.status_code == 201, created.text
    _set_state("public-model", status="published", visibility="public")

    public_list = content_client.get("/api/models", params={"q": "public-model"})
    assert public_list.status_code == 200
    assert public_list.json()["total"] == 1
    assert public_list.json()["models"][0]["slug"] == "public-model"

    public_detail = content_client.get("/api/models/public-model")
    assert public_detail.status_code == 200
    body = public_detail.json()
    assert body["status"] == "published"
    assert body["visibility"] == "public"
    assert "owner_user_id" not in body
    assert "owner" not in body
    assert "storage_path" not in str(body)
    assert "checksum" not in str(body)


def test_published_unlisted_direct_but_not_listed(
    content_client, content_fake_email
):
    account = _maker(
        content_client, content_fake_email, slug="unlisted-maker", display_name="Unlisted Maker"
    )
    created = _create_model(
        content_client, account, title="Unlisted Model", slug="unlisted-model"
    )
    assert created.status_code == 201, created.text
    _set_state("unlisted-model", status="published", visibility="unlisted")

    public_list = content_client.get("/api/models", params={"q": "unlisted-model"})
    assert public_list.json()["total"] == 0
    assert content_client.get("/api/models/unlisted-model").status_code == 200
    assert content_client.get("/api/models/unlisted-model").json()["visibility"] == "unlisted"

    own = content_client.get("/api/models/me/unlisted-model")
    assert own.status_code == 200
    assert own.json()["status"] == "published"
    assert own.json()["visibility"] == "unlisted"


def test_unpublish_removes_public_access(content_client, content_fake_email):
    account = _maker(
        content_client, content_fake_email, slug="unpublish-maker", display_name="Unpublish Maker"
    )
    created = _create_model(
        content_client, account, title="Unpublish Me", slug="unpublish-me"
    )
    assert created.status_code == 201, created.text
    _set_state("unpublish-me", status="published", visibility="public")

    response = content_client.post(
        "/api/models/me/unpublish-me/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "draft"
    assert response.json()["visibility"] == "private"

    assert content_client.get("/api/models/unpublish-me").status_code == 404
    assert content_client.get("/api/models", params={"q": "unpublish-me"}).json()["total"] == 0
    assert content_client.get("/api/models/me/unpublish-me").json()["status"] == "draft"


def test_incomplete_model_cannot_be_published(content_client, content_fake_email):
    account = _maker(
        content_client, content_fake_email, slug="incomplete-maker", display_name="Incomplete Maker"
    )
    created = _create_model(
        content_client,
        account,
        title="Incomplete Model",
        slug="incomplete-model",
        description=None,
    )
    assert created.status_code == 201, created.text

    publish = content_client.post(
        "/api/models/me/incomplete-model/publish",
        headers=content_headers(account["csrf_token"]),
    )
    assert publish.status_code == 409
    assert "description" in publish.json()["detail"].lower()

    # Metadata is complete, but no primary file exists in 1.8A.
    patched = content_client.patch(
        "/api/models/me/incomplete-model",
        json={"description": "Now described."},
        headers=content_headers(account["csrf_token"]),
    )
    assert patched.status_code == 200, patched.text
    publish_again = content_client.post(
        "/api/models/me/incomplete-model/publish",
        headers=content_headers(account["csrf_token"]),
    )
    assert publish_again.status_code == 409
    assert "file" in publish_again.json()["detail"].lower()

    own = content_client.get("/api/models/me/incomplete-model")
    assert own.status_code == 200
    assert own.json()["status"] == "draft"
    assert own.json()["visibility"] == "private"


def test_unpublish_rejects_draft_model(content_client, content_fake_email):
    account = _maker(
        content_client,
        content_fake_email,
        slug="unpublish-draft-maker",
        display_name="Unpublish Draft Maker",
    )
    created = _create_model(
        content_client,
        account,
        title="Draft Model",
        slug="draft-unpublish",
    )
    assert created.status_code == 201, created.text

    response = content_client.post(
        "/api/models/me/draft-unpublish/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 409, response.text
    assert "not published" in response.json()["detail"].lower()


def test_publish_rejects_already_published_model(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="already-published-maker",
        display_name="Already Published Maker",
    )
    created = _create_model(
        content_client,
        account,
        title="Already Published",
        slug="already-published",
    )
    assert created.status_code == 201, created.text
    _set_state("already-published", status="published", visibility="public")

    response = content_client.post(
        "/api/models/me/already-published/publish",
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 409, response.text
    assert "already published" in response.json()["detail"].lower()


def test_owner_can_delete_own_model(content_client, content_fake_email):
    account = _maker(
        content_client, content_fake_email, slug="delete-maker", display_name="Delete Maker"
    )
    created = _create_model(
        content_client, account, title="Delete Me", slug="delete-me"
    )
    assert created.status_code == 201, created.text

    response = content_client.delete(
        "/api/models/me/delete-me",
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 204
    assert content_client.get("/api/models/me/delete-me").status_code == 404
    assert content_client.get("/api/models/delete-me").status_code == 404
    assert content_client.get("/api/models/me").json()["total"] == 0


def test_legacy_seeds_remain_public_and_unmodifiable(
    content_client, content_fake_email
):
    account = _maker(
        content_client, content_fake_email, slug="legacy-maker", display_name="Legacy Maker"
    )
    detail = content_client.get("/api/models/starter-robot-arm")
    assert detail.status_code == 200
    assert detail.json()["status"] == "published"
    assert detail.json()["visibility"] == "public"

    assert content_client.get("/api/models/me/starter-robot-arm").status_code == 404
    assert (
        content_client.patch(
            "/api/models/me/starter-robot-arm",
            json={"title": "Hijacked"},
            headers=content_headers(account["csrf_token"]),
        ).status_code
        == 404
    )
    assert (
        content_client.delete(
            "/api/models/me/starter-robot-arm",
            headers=content_headers(account["csrf_token"]),
        ).status_code
        == 404
    )

    with SessionLocal() as db:
        model = db.query(Model).filter(Model.slug == "starter-robot-arm").one()
        assert model.owner_user_id is None
        assert model.status == "published"
        assert model.visibility == "public"


def test_public_dto_does_not_expose_internal_metadata(
    content_client, content_fake_email
):
    account = _maker(
        content_client, content_fake_email, slug="dto-maker", display_name="DTO Maker"
    )
    created = _create_model(
        content_client, account, title="DTO Model", slug="dto-model"
    )
    assert created.status_code == 201, created.text
    _set_state("dto-model", status="published", visibility="public")

    def assert_public_clean(value: object) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                assert key not in {
                    "owner_user_id",
                    "owner",
                    "storage_path",
                    "checksum",
                    "user_id",
                }
                assert_public_clean(item)
        elif isinstance(value, list):
            for item in value:
                assert_public_clean(item)

    assert_public_clean(content_client.get("/api/models/dto-model").json())
    assert_public_clean(content_client.get("/api/models/me/dto-model").json())
    assert_public_clean(content_client.get("/api/models/me").json())


def test_public_dto_excludes_file_storage_metadata(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="file-dto-maker",
        display_name="File DTO Maker",
    )
    created = _create_model(
        content_client,
        account,
        title="File DTO Model",
        slug="file-dto-model",
    )
    assert created.status_code == 201, created.text
    _attach_primary_file(created.json()["id"])
    _set_state("file-dto-model", status="published", visibility="public")

    public = content_client.get("/api/models/file-dto-model")
    assert public.status_code == 200, public.text
    public_body = public.json()
    assert public_body["files"][0]["filename"] == "part.glb"
    assert "storage_path" not in json.dumps(public_body)
    assert "checksum" not in json.dumps(public_body)
    assert "mime_type" not in public_body["files"][0]
    assert "purpose" not in public_body["files"][0]
    assert "is_current" not in public_body["files"][0]
    assert "superseded_at" not in public_body["files"][0]

    owner = content_client.get("/api/models/me/file-dto-model")
    assert owner.status_code == 200, owner.text
    owner_body = owner.json()
    assert owner_body["files"][0]["mime_type"] == "model/gltf-binary"
    assert owner_body["files"][0]["purpose"] == "primary"
    assert owner_body["files"][0]["is_current"] is True
    assert "storage_path" not in json.dumps(owner_body)
    assert "checksum" not in json.dumps(owner_body)


def test_csrf_required_on_all_mutations(content_client, content_fake_email):
    account = _maker(
        content_client, content_fake_email, slug="csrf-maker", display_name="CSRF Maker"
    )
    created = _create_model(
        content_client, account, title="CSRF Model", slug="csrf-model"
    )
    assert created.status_code == 201, created.text

    assert (
        content_client.post(
            "/api/models/me",
            json={"title": "No CSRF", "slug": "no-csrf"},
        ).status_code
        == 403
    )
    assert (
        content_client.patch(
            "/api/models/me/csrf-model",
            json={"title": "No CSRF"},
        ).status_code
        == 403
    )
    assert (
        content_client.post(
            "/api/models/me/csrf-model/publish"
        ).status_code
        == 403
    )
    assert (
        content_client.post(
            "/api/models/me/csrf-model/unpublish"
        ).status_code
        == 403
    )
    assert (
        content_client.delete("/api/models/me/csrf-model").status_code == 403
    )

    deleted = content_client.delete(
        "/api/models/me/csrf-model",
        headers=content_headers(account["csrf_token"]),
    )
    assert deleted.status_code == 204
