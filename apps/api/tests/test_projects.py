"""Project ownership, visibility and public-discovery tests."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Project, User
from app.db.session import SessionLocal
from app.main import app
from content_helpers import (
    ContentFakeEmailSender,
    create_creator_via_api,
    create_project_via_api,
    create_verified_content,
    login_as,
)

PROJECT_KEYS = {
    "id",
    "slug",
    "title",
    "summary",
    "description",
    "status",
    "visibility",
    "creator",
    "created_at",
    "updated_at",
}
PRIVATE_PROJECT_FIELDS = {
    "email",
    "user_id",
    "owner_user_id",
    "owner",
    "creator_author_id",
    "sessions",
    "csrf_token",
}


def _ensure_creator(client, csrf_token: str, *, slug: str, display_name: str) -> dict:
    response = create_creator_via_api(
        client, csrf_token, display_name=display_name, slug=slug
    )
    if response.status_code == 201:
        return response.json()
    assert response.status_code == 409, response.text
    me = client.get("/api/creators/me")
    assert me.status_code == 200
    assert me.json()["slug"] == slug
    return me.json()


def _account_with_project(
    client,
    sender: ContentFakeEmailSender,
    *,
    title: str,
    slug: str,
    creator_slug: str,
    visibility: str = "private",
    status: str = "draft",
) -> tuple[dict, dict]:
    account = create_verified_content(client, sender, name=title.title())
    _ensure_creator(
        client, account["csrf_token"], slug=creator_slug, display_name=title.title()
    )
    project = create_project_via_api(
        client,
        account["csrf_token"],
        title=title,
        slug=slug,
        summary=f"Summary for {slug}",
        description=f"Description for {slug}",
    ).json()
    if visibility != "private":
        response = client.patch(
            f"/api/projects/me/{slug}",
            json={"visibility": visibility},
            headers={"X-CSRF-Token": account["csrf_token"]},
        )
        assert response.status_code == 200, response.text
        project = response.json()
    if status != "draft":
        response = client.post(
            f"/api/projects/me/{slug}/publish",
            headers={"X-CSRF-Token": account["csrf_token"]},
        )
        assert response.status_code == 200, response.text
        project = response.json()
    assert project["visibility"] == visibility
    assert project["status"] == status
    return account, project


def test_create_project_defaults_to_private_draft_and_returns_public_shape(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="maker-one",
        display_name="Maker One",
    )
    response = create_project_via_api(
        content_client,
        account["csrf_token"],
        title="Line Follower",
        slug="line-follower",
        summary="A two-sensor line follower.",
        description="Build notes and firmware outline.",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == PROJECT_KEYS
    assert body["slug"] == "line-follower"
    assert body["title"] == "Line Follower"
    assert body["summary"] == "A two-sensor line follower."
    assert body["description"] == "Build notes and firmware outline."
    assert body["status"] == "draft"
    assert body["visibility"] == "private"
    assert body["creator"] == {"slug": "maker-one", "display_name": "Maker One"}
    assert body["created_at"] and body["updated_at"]
    for field in PRIVATE_PROJECT_FIELDS:
        assert field not in body

    # The owner can read the full detail of their own draft.
    own = content_client.get("/api/projects/me/line-follower")
    assert own.status_code == 200
    assert own.json() == body

    # Public discovery never sees a private draft.
    assert content_client.get("/api/projects/line-follower").status_code == 404
    public_list = content_client.get("/api/projects?limit=100")
    assert public_list.status_code == 200
    assert public_list.json()["total"] == 0
    assert public_list.json()["projects"] == []


def test_project_create_rejects_client_supplied_state_or_owner(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client, account["csrf_token"], slug="maker-two", display_name="Maker Two"
    )
    for field in ("status", "visibility", "owner_user_id", "owner_id"):
        payload = {"title": "Attempted Override", "slug": "override-attempt"}
        payload[field] = "published"
        response = content_client.post(
            "/api/projects",
            json=payload,
            headers={"X-CSRF-Token": account["csrf_token"]},
        )
        assert response.status_code == 422, (field, response.text)


def test_project_requires_a_creator_profile(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    response = create_project_via_api(
        content_client, account["csrf_token"], title="No Creator", slug="no-creator"
    )
    assert response.status_code == 409
    assert "creator" in response.json()["detail"].lower()


def test_list_mine_includes_all_states_but_public_list_only_published_public(
    content_client, content_fake_email: ContentFakeEmailSender
):
    alice, alice_project = _account_with_project(
        content_client,
        content_fake_email,
        title="Alice Draft",
        slug="alice-draft",
        creator_slug="alice-draft-maker",
    )
    bob, bob_project = _account_with_project(
        content_client,
        content_fake_email,
        title="Bob Public",
        slug="bob-public",
        creator_slug="bob-public-maker",
        visibility="public",
        status="published",
    )

    # The shared client is currently Bob's session; switch back to Alice.
    login_as(content_client, alice)
    mine = content_client.get("/api/projects/me")
    assert mine.status_code == 200
    mine_body = mine.json()
    assert mine_body["total"] == 1
    assert [item["slug"] for item in mine_body["projects"]] == ["alice-draft"]

    public = content_client.get("/api/projects?limit=100")
    assert public.status_code == 200
    public_body = public.json()
    assert public_body["total"] == 1
    assert [item["slug"] for item in public_body["projects"]] == ["bob-public"]
    assert alice_project["slug"] not in {item["slug"] for item in public_body["projects"]}
    assert bob_project["slug"] in {item["slug"] for item in public_body["projects"]}


def test_publish_unpublish_and_visibility_transitions(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account, project = _account_with_project(
        content_client,
        content_fake_email,
        title="Transition Project",
        slug="transition-project",
        creator_slug="transition-maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}

    # Publishing a private draft stays private; it is not public discovery.
    published = content_client.post(
        "/api/projects/me/transition-project/publish", headers=headers
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["visibility"] == "private"
    assert content_client.get("/api/projects/transition-project").status_code == 404
    assert "transition-project" not in {
        item["slug"] for item in content_client.get("/api/projects?limit=100").json()["projects"]
    }

    # Make it public and publish again; only now is it publicly discoverable.
    updated = content_client.patch(
        "/api/projects/me/transition-project",
        json={"visibility": "public"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["visibility"] == "public"
    # Visibility change alone does not revert a published project.
    assert updated.json()["status"] == "published"
    assert content_client.get("/api/projects/transition-project").status_code == 200

    # Unpublish returns it to draft while preserving public visibility.
    unpublished = content_client.post(
        "/api/projects/me/transition-project/unpublish", headers=headers
    )
    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "draft"
    assert unpublished.json()["visibility"] == "public"
    assert content_client.get("/api/projects/transition-project").status_code == 404
    assert "transition-project" not in {
        item["slug"]
        for item in content_client.get("/api/projects?limit=100").json()["projects"]
    }

    # Draft + public still requires the published status to become discoverable.
    republished = content_client.post(
        "/api/projects/me/transition-project/publish", headers=headers
    )
    assert republished.status_code == 200
    assert republished.json()["status"] == "published"
    assert republished.json()["visibility"] == "public"
    assert content_client.get("/api/projects/transition-project").status_code == 200
    assert "transition-project" in {
        item["slug"]
        for item in content_client.get("/api/projects?limit=100").json()["projects"]
    }


def test_unlisted_project_is_directly_visible_but_not_listed(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account, project = _account_with_project(
        content_client,
        content_fake_email,
        title="Unlisted Build",
        slug="unlisted-build",
        creator_slug="unlisted-maker",
        visibility="unlisted",
        status="published",
    )
    assert project["visibility"] == "unlisted"
    assert project["status"] == "published"

    # Direct URL is available without authentication.
    direct = content_client.get("/api/projects/unlisted-build")
    assert direct.status_code == 200
    assert direct.json()["slug"] == "unlisted-build"
    assert direct.json()["visibility"] == "unlisted"

    # But it must not appear in public search or listings.
    public_list = content_client.get("/api/projects?limit=100")
    assert public_list.status_code == 200
    assert public_list.json()["total"] == 0
    assert public_list.json()["projects"] == []
    assert content_client.get("/api/projects?q=Unlisted").json()["total"] == 0
    assert content_client.get("/api/projects?creator=unlisted-maker").json()["total"] == 0


def test_private_and_draft_projects_are_isolated_from_other_accounts(
    content_client, content_fake_email: ContentFakeEmailSender
):
    alice, alice_project = _account_with_project(
        content_client,
        content_fake_email,
        title="Alice Private",
        slug="alice-private",
        creator_slug="alice-private-maker",
    )
    with TestClient(app) as bob_client:
        bob = create_verified_content(
            bob_client, content_fake_email, name="Bob"
        )
        _ensure_creator(
            bob_client, bob["csrf_token"], slug="bob-maker", display_name="Bob"
        )

        # No read, update or delete by another account.
        assert bob_client.get("/api/projects/me/alice-private").status_code == 404
        assert (
            bob_client.patch(
                "/api/projects/me/alice-private",
                json={"title": "Stolen"},
                headers={"X-CSRF-Token": bob["csrf_token"]},
            ).status_code
            == 404
        )
        assert (
            bob_client.delete(
                "/api/projects/me/alice-private",
                headers={"X-CSRF-Token": bob["csrf_token"]},
            ).status_code
            == 404
        )
        assert (
            bob_client.post(
                "/api/projects/me/alice-private/publish",
                headers={"X-CSRF-Token": bob["csrf_token"]},
            ).status_code
            == 404
        )
        assert bob_client.get("/api/projects/alice-private").status_code == 404
        assert "alice-private" not in {
            item["slug"]
            for item in bob_client.get("/api/projects?limit=100").json()["projects"]
        }
        assert "alice-private" not in {
            item["slug"]
            for item in bob_client.get("/api/projects/me").json()["projects"]
        }

    with SessionLocal() as db:
        project = db.scalar(select(Project).where(Project.slug == "alice-private"))
        assert project is not None
        assert project.owner_user_id == _user_id(db, alice["email"])
        assert project.title == "Alice Private"
        assert project.status == "draft"
        assert project.visibility == "private"


def test_owner_can_update_delete_and_own_project_access(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account, _ = _account_with_project(
        content_client,
        content_fake_email,
        title="Owner Project",
        slug="owner-project",
        creator_slug="owner-maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}

    assert content_client.patch(
        "/api/projects/me/owner-project",
        json={"title": "Owner Project Renamed", "summary": "New summary"},
        headers=headers,
    ).status_code == 200
    updated = content_client.get("/api/projects/me/owner-project").json()
    assert updated["title"] == "Owner Project Renamed"
    assert updated["summary"] == "New summary"

    # Missing CSRF is rejected for mutations.
    assert (
        content_client.patch(
            "/api/projects/me/owner-project", json={"title": "No CSRF"}
        ).status_code
        == 403
    )

    assert content_client.delete("/api/projects/me/owner-project", headers=headers).status_code == 204
    assert content_client.get("/api/projects/me/owner-project").status_code == 404
    assert content_client.get("/api/projects/owner-project").status_code == 404
    assert content_client.get("/api/projects?limit=100").json()["total"] == 0


def test_unauthenticated_project_mutations_require_a_session(
    content_client,
):
    assert create_project_via_api(
        content_client, "", title="Anonymous", slug="anonymous-project"
    ).status_code == 401
    assert content_client.get("/api/projects/me").status_code == 401
    assert (
        content_client.patch(
            "/api/projects/me/some-project", json={"title": "X"}
        ).status_code
        == 401
    )
    assert (
        content_client.delete("/api/projects/me/some-project").status_code == 401
    )
    assert (
        content_client.post(
            "/api/projects/me/some-project/publish"
        ).status_code
        == 401
    )


def test_public_listing_filters_search_and_creator(
    content_client, content_fake_email: ContentFakeEmailSender
):
    _account_with_project(
        content_client,
        content_fake_email,
        title="Laser Cutter",
        slug="laser-cutter",
        creator_slug="laser-maker",
        visibility="public",
        status="published",
    )
    _account_with_project(
        content_client,
        content_fake_email,
        title="3D Printer Frame",
        slug="printer-frame",
        creator_slug="printer-maker",
        visibility="public",
        status="published",
    )
    _account_with_project(
        content_client,
        content_fake_email,
        title="Hidden Robot",
        slug="hidden-robot",
        creator_slug="hidden-maker",
        visibility="private",
        status="published",
    )

    search = content_client.get("/api/projects?q=Laser")
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["projects"][0]["slug"] == "laser-cutter"

    creator_filter = content_client.get("/api/projects?creator=laser-maker")
    assert creator_filter.status_code == 200
    assert creator_filter.json()["total"] == 1
    assert creator_filter.json()["projects"][0]["slug"] == "laser-cutter"

    # Unlisted/draft/private never leak through the public list or search.
    assert content_client.get("/api/projects?q=Hidden").json()["total"] == 0
    assert content_client.get("/api/projects?creator=hidden-maker").json()["total"] == 0


def test_project_slug_is_unique_and_normalized(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client, account["csrf_token"], slug="slug-maker", display_name="Slug Maker"
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}

    first = create_project_via_api(
        content_client, account["csrf_token"], title="My Project"
    )
    assert first.status_code == 201, first.text
    assert first.json()["slug"] == "my-project"

    duplicate = create_project_via_api(
        content_client, account["csrf_token"], title="Duplicate", slug="my-project"
    )
    assert duplicate.status_code == 409

    normalized = create_project_via_api(
        content_client,
        account["csrf_token"],
        title="Bad Slug!",
        slug="Bad Slug!",
    )
    assert normalized.status_code == 201, normalized.text
    assert normalized.json()["slug"] == "bad-slug"

    short = content_client.post(
        "/api/projects",
        json={"title": "Short", "slug": "ab"},
        headers=headers,
    )
    assert short.status_code == 422

    extra = content_client.post(
        "/api/projects",
        json={"title": "Extra", "owner_user_id": 1},
        headers=headers,
    )
    assert extra.status_code == 422


def _user_id(db, email: str) -> int:
    value = db.scalar(select(User.id).where(User.email == email))
    assert value is not None
    return value