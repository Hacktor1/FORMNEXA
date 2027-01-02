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
from test_project_assets import _glb, _png, _upload

PROJECT_KEYS = {
    "id",
    "slug",
    "title",
    "summary",
    "description",
    "status",
    "visibility",
    "creator",
    "category",
    "license",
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
    assert set(body) == PROJECT_KEYS | {"lineage", "releases", "hardware", "guide"}
    assert body["hardware"] is None
    assert body["slug"] == "line-follower"
    assert body["title"] == "Line Follower"
    assert body["summary"] == "A two-sensor line follower."
    assert body["description"] == "Build notes and firmware outline."
    assert body["status"] == "draft"
    assert body["visibility"] == "private"
    assert body["creator"] == {"slug": "maker-one", "display_name": "Maker One"}
    assert body["category"] is None
    assert body["license"] is None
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


def test_owned_project_filters_and_pagination(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="filter-maker",
        display_name="Filter Maker",
    )
    cases = [
        ("alpha-draft", "private", "draft"),
        ("beta-draft-public", "public", "draft"),
        ("gamma-published-public", "public", "published"),
        ("delta-published-unlisted", "unlisted", "published"),
    ]
    for slug, visibility, status in cases:
        project = create_project_via_api(
            content_client,
            account["csrf_token"],
            title=f"Project {slug}",
            slug=slug,
            summary=f"Summary {slug}",
            description=f"Description {slug}",
        )
        assert project.status_code == 201, project.text
        if visibility != "private":
            response = content_client.patch(
                f"/api/projects/me/{slug}",
                json={"visibility": visibility},
                headers={"X-CSRF-Token": account["csrf_token"]},
            )
            assert response.status_code == 200, response.text
        if status != "draft":
            response = content_client.post(
                f"/api/projects/me/{slug}/publish",
                headers={"X-CSRF-Token": account["csrf_token"]},
            )
            assert response.status_code == 200, response.text

    login_as(content_client, account)

    drafts = content_client.get("/api/projects/me?status=draft&limit=100")
    assert drafts.status_code == 200
    draft_body = drafts.json()
    assert draft_body["total"] == 2
    assert {item["slug"] for item in draft_body["projects"]} == {
        "alpha-draft",
        "beta-draft-public",
    }

    published_public = content_client.get(
        "/api/projects/me?status=published&visibility=public&limit=100"
    )
    assert published_public.status_code == 200
    assert published_public.json()["total"] == 1
    assert [item["slug"] for item in published_public.json()["projects"]] == [
        "gamma-published-public"
    ]

    # Filters do not leak another creator's rows or mixed states.
    unlisted_only = content_client.get("/api/projects/me?visibility=unlisted&limit=100")
    assert [item["slug"] for item in unlisted_only.json()["projects"]] == [
        "delta-published-unlisted"
    ]

    page_one = content_client.get("/api/projects/me?status=draft&limit=1&offset=0")
    page_two = content_client.get("/api/projects/me?status=draft&limit=1&offset=1")
    assert page_one.json()["total"] == 2
    assert [item["slug"] for item in page_one.json()["projects"]] == [
        "beta-draft-public"
    ]
    assert [item["slug"] for item in page_two.json()["projects"]] == ["alpha-draft"]

    invalid = content_client.get("/api/projects/me?status=archived")
    assert invalid.status_code == 422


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


def test_project_catalog_metadata_and_validation(
    content_client, content_fake_email: ContentFakeEmailSender
):
    catalog = content_client.get("/api/projects/catalog")
    assert catalog.status_code == 200, catalog.text
    categories = {item["slug"]: item for item in catalog.json()["categories"]}
    licenses = {item["name"]: item for item in catalog.json()["licenses"]}
    assert "electronics" in categories
    assert "CC BY 4.0" in licenses

    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="catalog-maker",
        display_name="Catalog Maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}

    created = create_project_via_api(
        content_client,
        account["csrf_token"],
        title="Catalog Project",
        slug="catalog-project",
        category_id=categories["electronics"]["id"],
        license_id=licenses["CC BY 4.0"]["id"],
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["category"]["slug"] == "electronics"
    assert body["license"]["name"] == "CC BY 4.0"

    updated = content_client.patch(
        "/api/projects/me/catalog-project",
        json={
            "category_id": categories["mechanical-engineering"]["id"],
            "license_id": licenses["CC BY-SA 4.0"]["id"],
        },
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["category"]["slug"] == "mechanical-engineering"
    assert updated.json()["license"]["name"] == "CC BY-SA 4.0"

    invalid = content_client.patch(
        "/api/projects/me/catalog-project",
        json={"category_id": 999_999_999},
        headers=headers,
    )
    assert invalid.status_code == 422

    cleared = content_client.patch(
        "/api/projects/me/catalog-project",
        json={"category_id": None, "license_id": None},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["category"] is None
    assert cleared.json()["license"] is None

    # Public metadata only counts published public projects, not drafts/private.
    public_project = create_project_via_api(
        content_client,
        account["csrf_token"],
        title="Catalog Public",
        slug="catalog-public",
        category_id=categories["electronics"]["id"],
        license_id=licenses["CC0 1.0"]["id"],
    )
    assert public_project.status_code == 201
    content_client.patch(
        "/api/projects/me/catalog-public",
        json={"visibility": "public"},
        headers=headers,
    )
    content_client.post(
        "/api/projects/me/catalog-public/publish",
        headers=headers,
    )
    meta = content_client.get("/api/projects/meta")
    assert meta.status_code == 200
    counts = {item["slug"]: item["count"] for item in meta.json()["categories"]}
    assert counts["electronics"] >= 1
    assert "content_types" in meta.json()


def test_public_creator_profile_and_project_listing_are_isolated(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="visible-maker",
        display_name="Visible Maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}
    content_client.patch(
        "/api/creators/me",
        json={
            "biography": "Building practical tools.",
            "website": "https://example.test/visible-maker",
        },
        headers=headers,
    )

    def make(slug: str, visibility: str, status: str):
        response = create_project_via_api(
            content_client,
            account["csrf_token"],
            title=f"Visible {slug}",
            slug=slug,
            summary=f"Summary {slug}",
        )
        assert response.status_code == 201, response.text
        if visibility != "private":
            response = content_client.patch(
                f"/api/projects/me/{slug}",
                json={"visibility": visibility},
                headers=headers,
            )
            assert response.status_code == 200, response.text
        if status != "draft":
            response = content_client.post(
                f"/api/projects/me/{slug}/publish",
                headers=headers,
            )
            assert response.status_code == 200, response.text

    make("visible-public", "public", "published")
    make("visible-unlisted", "unlisted", "published")
    make("visible-private", "private", "published")
    make("visible-draft", "public", "draft")

    profile = content_client.get("/api/creators/visible-maker")
    assert profile.status_code == 200
    body = profile.json()
    assert set(body) == {
        "slug",
        "display_name",
        "biography",
        "profile_image_url",
        "website",
        "created_at",
        "updated_at",
    }
    assert body["display_name"] == "Visible Maker"
    assert body["biography"] == "Building practical tools."
    assert body["website"] == "https://example.test/visible-maker"
    assert "email" not in body
    assert "user_id" not in body

    projects = content_client.get(
        "/api/creators/visible-maker/projects?limit=100"
    )
    assert projects.status_code == 200
    project_body = projects.json()
    assert project_body["total"] == 1
    assert [item["slug"] for item in project_body["projects"]] == [
        "visible-public"
    ]
    assert project_body["projects"][0]["creator"]["slug"] == "visible-maker"

    public = content_client.get("/api/projects?creator=visible-maker&limit=100")
    assert public.json()["total"] == 1
    assert [item["slug"] for item in public.json()["projects"]] == [
        "visible-public"
    ]
    assert content_client.get("/api/projects?q=visible-private").json()["total"] == 0
    assert content_client.get("/api/projects?q=visible-draft").json()["total"] == 0

    # A creator without published projects still has a valid profile and empty listing.
    other = create_verified_content(content_client, content_fake_email, name="Idle")
    _ensure_creator(
        content_client,
        other["csrf_token"],
        slug="idle-maker",
        display_name="Idle Maker",
    )
    idle_profile = content_client.get("/api/creators/idle-maker")
    assert idle_profile.status_code == 200
    assert idle_profile.json()["display_name"] == "Idle Maker"
    idle_projects = content_client.get(
        "/api/creators/idle-maker/projects?limit=100"
    )
    assert idle_projects.status_code == 200
    assert idle_projects.json()["total"] == 0
    assert idle_projects.json()["projects"] == []
    assert content_client.get("/api/creators/no-such-maker").status_code == 404


def test_workspace_counts_recent_and_requires_auth(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="workspace-maker",
        display_name="Workspace Maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}

    def make(slug: str, visibility: str, status: str):
        response = create_project_via_api(
            content_client,
            account["csrf_token"],
            title=f"Workspace {slug}",
            slug=slug,
        )
        assert response.status_code == 201, response.text
        project = response.json()
        if visibility != "private":
            response = content_client.patch(
                f"/api/projects/me/{slug}",
                json={"visibility": visibility},
                headers=headers,
            )
            assert response.status_code == 200, response.text
        if status != "draft":
            response = content_client.post(
                f"/api/projects/me/{slug}/publish",
                headers=headers,
            )
            assert response.status_code == 200, response.text
        return response.json()

    make("workspace-draft", "private", "draft")
    make("workspace-public", "public", "published")
    make("workspace-unlisted", "unlisted", "published")
    make("workspace-private", "private", "published")

    workspace = content_client.get("/api/workspace")
    assert workspace.status_code == 200
    counts = workspace.json()["counts"]
    assert counts == {
        "total": 4,
        "drafts": 1,
        "published": 3,
        "private": 2,
        "unlisted": 1,
        "public": 1,
    }
    recent = workspace.json()["recent"]
    assert len(recent) == 4
    assert recent[0]["slug"] == "workspace-private"  # last publish bumps updated_at
    for project in recent:
        assert set(project) == PROJECT_KEYS - {"description"}
        assert "description" not in project
        assert "email" not in project
        assert "user_id" not in project
        assert "owner_user_id" not in project

    anonymous = TestClient(app)
    assert anonymous.get("/api/workspace").status_code == 401


def test_public_filters_content_types_sorting_and_pagination(
    content_client, content_fake_email: ContentFakeEmailSender
):
    account = create_verified_content(content_client, content_fake_email)
    _ensure_creator(
        content_client,
        account["csrf_token"],
        slug="filter-maker",
        display_name="Filter Maker",
    )
    headers = {"X-CSRF-Token": account["csrf_token"]}
    catalog = content_client.get("/api/projects/catalog").json()
    categories = {item["slug"]: item for item in catalog["categories"]}

    def make(
        slug: str,
        title: str,
        *,
        category: str,
        visibility: str,
        status: str = "published",
        assets: tuple[tuple[str, bytes, str], ...] = (),
    ):
        response = create_project_via_api(
            content_client,
            account["csrf_token"],
            title=title,
            slug=slug,
            summary=f"{title} summary",
            category_id=categories[category]["id"],
        )
        assert response.status_code == 201, response.text
        if visibility != "private":
            response = content_client.patch(
                f"/api/projects/me/{slug}",
                json={"visibility": visibility},
                headers=headers,
            )
            assert response.status_code == 200, response.text
        if status != "draft":
            response = content_client.post(
                f"/api/projects/me/{slug}/publish",
                headers=headers,
            )
            assert response.status_code == 200, response.text
        for filename, data, content_type in assets:
            response = _upload(
                content_client,
                account,
                slug,
                filename,
                data,
                content_type=content_type,
            )
            assert response.status_code == 201, response.text
        return response.json()

    make(
        "alpha-sensor",
        "Alpha Sensor",
        category="electronics",
        visibility="public",
        assets=(
            ("alpha.glb", _glb(), "model/gltf-binary"),
            ("alpha.png", _png(), "image/png"),
        ),
    )
    make(
        "beta-robot",
        "Beta Robot",
        category="robotics",
        visibility="public",
        assets=(("beta.glb", _glb(), "model/gltf-binary"),),
    )
    make(
        "plain-board",
        "Plain Board",
        category="electronics",
        visibility="public",
    )
    make(
        "hidden-cabinet",
        "Hidden Cabinet",
        category="electronics",
        visibility="unlisted",
        assets=(("hidden.png", _png(), "image/png"),),
    )
    make(
        "secret-box",
        "Secret Box",
        category="robotics",
        visibility="private",
        status="draft",
    )

    public = content_client.get("/api/projects?limit=100")
    assert public.status_code == 200
    body = public.json()
    assert body["total"] == 3
    assert {item["slug"] for item in body["projects"]} == {
        "alpha-sensor",
        "beta-robot",
        "plain-board",
    }

    def filter(params: str) -> set[str]:
        response = content_client.get(f"/api/projects?{params}&limit=100")
        assert response.status_code == 200, response.text
        assert response.json()["total"] == len(response.json()["projects"])
        return {item["slug"] for item in response.json()["projects"]}

    assert filter("content_type=image") == {"alpha-sensor"}
    assert filter("content_type=3d_model") == {"alpha-sensor", "beta-robot"}
    assert filter("content_type=mixed") == {"alpha-sensor"}
    assert filter("content_type=none") == {"plain-board"}
    assert filter("category=robotics") == {"beta-robot"}
    assert filter("q=Alpha") == {"alpha-sensor"}

    # Default ordering is newest-created first.
    default = content_client.get("/api/projects?limit=100").json()
    assert [item["slug"] for item in default["projects"]][0] == "plain-board"
    assert [item["slug"] for item in default["projects"]][1] == "beta-robot"

    # Updated sorting is explicit and uses server-side updated_at.
    content_client.patch(
        "/api/projects/me/alpha-sensor",
        json={"summary": "Alpha sensor network, updated."},
        headers=headers,
    )
    updated_first = content_client.get(
        "/api/projects?sort=updated&limit=100"
    ).json()
    assert updated_first["projects"][0]["slug"] == "alpha-sensor"

    page_one = content_client.get("/api/projects?limit=1&offset=1").json()
    assert page_one["total"] == 3
    assert page_one["count"] == 1
    assert page_one["limit"] == 1
    assert page_one["offset"] == 1
    assert page_one["projects"][0]["slug"] == "beta-robot"

    creator_page = content_client.get(
        "/api/creators/filter-maker/projects?limit=100"
    )
    assert creator_page.status_code == 200
    assert {item["slug"] for item in creator_page.json()["projects"]} == {
        "alpha-sensor",
        "beta-robot",
        "plain-board",
    }
    assert content_client.get(
        "/api/creators/filter-maker/projects?content_type=none"
    ).json()["total"] == 1
    assert content_client.get(
        "/api/creators/filter-maker/projects?category=robotics"
    ).json()["total"] == 1

    # Unlisted is direct-URL reachable but absent from lists; private/draft is 404.
    assert content_client.get("/api/projects/hidden-cabinet").status_code == 200
    assert content_client.get("/api/projects/secret-box").status_code == 404

    assert content_client.get("/api/projects?sort=bogus").status_code == 422
    assert content_client.get("/api/projects?content_type=bogus").status_code == 422
    assert content_client.get("/api/projects?limit=0").status_code == 422

def test_fork_pins_earlier_public_release_and_preserves_terms(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Before", slug="origin",
                                     creator_slug="upstream", visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    licenses = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    edit = "/api/projects/me/origin"
    path = "/api/projects/origin/releases/1/fork"
    assert c.post(path, headers=h).status_code == 404
    assert c.patch(edit, headers=h, json={"license_id": licenses["CC BY-SA 4.0"]}).is_success
    first = c.post(edit + "/publish", headers=h).json()["releases"][0]
    assert first["can_fork"] and first["number"] == 1
    assert c.post(edit + "/publish", headers=h).json()["releases"] == [first]
    assert c.patch(edit, headers=h, json={"title": "After"}).is_success
    releases = c.get("/api/projects/origin").json()["releases"]
    assert releases[0]["number"] == 2 and releases[1] == first
    c.cookies.clear()
    assert c.post(path).status_code == 401
    other = create_verified_content(c, content_fake_email, name="Second Creator")
    h2 = {"X-CSRF-Token": other["csrf_token"]}
    assert c.post(path, headers=h2).status_code == 409
    _ensure_creator(c, other["csrf_token"], slug="second-maker", display_name="Second Creator")
    assert c.post(path).status_code == 403
    assert c.post(path.replace("/1/", "/3/"), headers=h2).status_code == 404
    response = c.post(path, headers=h2)
    assert response.status_code == 201, response.text
    fork = response.json()
    assert (fork["title"], fork["visibility"], fork["status"]) == ("Before", "private", "draft")
    assert fork["creator"]["slug"] == "second-maker"
    assert fork["lineage"][0]["creator"]["slug"] == "upstream"
    assert fork["lineage"][0]["number"] == 1
    assert fork["license"]["name"] == "CC BY-SA 4.0"
    assert c.get("/api/projects/" + fork["slug"]).status_code == 404
    mine = "/api/projects/me/" + fork["slug"]
    for changes in ({"license_id": None}, {"license_id": licenses["CC BY 4.0"]}, {"lineage": []}):
        assert c.patch(mine, headers=h2, json=changes).status_code == 422
    assert c.patch(edit, headers=h2, json={"title": "No"}).status_code == 404
    assert c.delete(mine, headers=h2).is_success


def test_uncertain_and_hidden_releases_cannot_be_forked(content_client, content_fake_email):
    c = content_client
    owner, project = _account_with_project(c, content_fake_email, title="Unknown", slug="unknown",
                                           creator_slug="publisher", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    assert not project["releases"][0]["can_fork"]
    edit = "/api/projects/me/unknown"
    path = "/api/projects/unknown/releases/{}/fork"
    assert c.post(path.format(1), headers=h).status_code == 409
    licenses = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    for name in ("Custom", "CC BY-NC 4.0", "CC BY 4.0"):
        current = c.patch(edit, headers=h, json={"license_id": licenses[name]}).json()
        assert current["releases"][0]["can_fork"] == (name != "Custom")
    assert c.post(path.format(2), headers=h).status_code == 409
    assert c.post(path.format(3), headers=h).status_code == 409
    for visibility in ("unlisted", "private"):
        result = c.patch(edit, headers=h, json={"visibility": visibility})
        assert result.json()["releases"] == []
        assert c.post(path.format(4), headers=h).status_code == 404


def test_private_follows_exclude_hidden_updates(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Watch", slug="watch",
                                     creator_slug="watched", visibility="public", status="published")
    target = "/api/creators/watched/follow"
    feed = "/api/creators/me/following"
    assert c.post(target, headers={"X-CSRF-Token": owner["csrf_token"]}).status_code == 409
    c.cookies.clear()
    assert c.get(feed).status_code == 401
    assert c.get(target).status_code == 401
    member = create_verified_content(c, content_fake_email, name="Follower")
    h = {"X-CSRF-Token": member["csrf_token"]}
    assert c.post(target).status_code == 403
    for _ in range(2):
        assert c.post(target, headers=h).json() == {"following": True}
    assert c.get(target).json()["following"]
    result = c.get(feed).json()
    assert len(result["creators"]) == 1
    assert [x["slug"] for x in result["projects"]] == ["watch"]
    assert "followers" not in c.get("/api/creators/watched").json()
    c.cookies.clear()
    owner = login_as(c, owner)
    assert c.get(feed).json()["creators"] == []
    assert c.patch("/api/projects/me/watch", json={"visibility": "unlisted"},
                   headers={"X-CSRF-Token": owner["csrf_token"]}).is_success
    c.cookies.clear()
    member = login_as(c, member)
    assert c.get(feed).json()["projects"] == []
    assert c.delete(target).status_code == 403
    assert c.delete(target, headers={"X-CSRF-Token": member["csrf_token"]}).json() == {"following": False}
    assert c.get(feed).json()["creators"] == []


def test_thread_moderation_and_abuse(content_client, content_fake_email):
    from app.services.moderation import resolve
    from app.db.models import ContentReport
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Thread", slug="thread",
                                     creator_slug="author-one", visibility="public", status="published")
    path = "/api/projects/thread/comments"
    headers = {"X-CSRF-Token": owner["csrf_token"]}
    assert c.post(path, json={"body": "test"}).status_code == 403
    assert c.post(path, headers=headers, json={"body": "  "}).status_code == 422
    assert c.post(path, headers=headers, json={"body": "x", "version": 99}).status_code == 404
    root = c.post(path, headers=headers, json={"body": "Question", "version": 1}).json()["id"]
    c.cookies.clear()
    assert not c.get(path).json()["threads"][0]["can_hide"]
    assert c.post(path, json={"body": "x"}).status_code == 401
    member = create_verified_content(c, content_fake_email)
    h = {"X-CSRF-Token": member["csrf_token"]}
    assert c.post(path, headers=h, json={"body": "x"}).status_code == 403
    _ensure_creator(c, member["csrf_token"], slug="replier", display_name="Replier")
    assert c.delete(f"{path}/{root}", headers=h).status_code == 404
    reply = c.post(path, headers=h, json={"body": "Answer", "parent_id": root}).json()["id"]
    assert c.post(path, headers=h, json={"body": "x", "parent_id": reply}).status_code == 404
    assert c.get(path).json()["threads"][0]["replies"][0]["version"] == 1
    for _ in range(2):
        assert c.post("/api/reports", headers=h, json={
            "kind": "comment", "slug": str(root), "reason": "spam"}).status_code == 202
    with SessionLocal.begin() as db:
        report = db.scalars(select(ContentReport).where(ContentReport.kind == "comment")).one()
        resolve(db, report.id, "unpublished", "operator")
    assert c.get(path).json()["threads"] == []
    assert c.get("/api/projects/thread").status_code == 200
    assert c.post(path, headers=h, json={"body": "reply", "parent_id": root}).status_code == 404
    for _ in range(10):
        response = c.post(path, headers=h, json={"body": "test"})
    assert response.status_code == 429


def test_collection_privacy_and_visibility(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Item", slug="item",
                                     creator_slug="saved-maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    url = "/api/collections"
    public = url + "/creator/saved-maker"
    assert c.post(url, json={"title": "Private"}).status_code == 403
    cid = c.post(url, headers=h, json={"title": "Private"}).json()["id"]
    mine = f"{url}/{cid}"
    assert c.get(public).json() == []
    for target in ("project/item", "model/smart-lock"):
        for _ in range(2):
            assert c.post(mine + "/" + target + "?saved=true", headers=h).status_code == 200
    assert len(c.get(url + "/me").json()[0]["items"]) == 2
    assert c.patch(mine, headers=h, json={"public": True}).is_success
    assert len(c.get(public).json()[0]["items"]) == 2
    assert c.patch("/api/projects/me/item", headers=h, json={"visibility": "unlisted"}).is_success
    assert len(c.get(public).json()[0]["items"]) == 1
    assert c.post(mine + "/project/item?saved=true", headers=h).status_code == 404
    c.cookies.clear()
    assert c.get(url + "/me").status_code == 401
    other = create_verified_content(c, content_fake_email)
    other_h = {"X-CSRF-Token": other["csrf_token"]}
    assert c.delete(mine, headers=other_h).status_code == 404
    assert c.patch(mine, headers=other_h, json={"public": False}).status_code == 404
    assert c.get(url + "/me").json() == []
    c.cookies.clear()
    h = {"X-CSRF-Token": login_as(c, owner)["csrf_token"]}
    assert c.patch(mine, headers=h, json={"public": False}).is_success
    assert not c.get(public).json()
    assert c.delete(mine, headers=h).status_code == 204
    assert not c.get(url + "/me").json()


def test_private_inbox(content_client, content_fake_email):
    c = content_client
    url = "/api/inbox"
    assert c.get(url).status_code == 401
    owner, _ = _account_with_project(c, content_fake_email, title="Watch", slug="watch",
                                     creator_slug="watched", visibility="public", status="published")
    comments = "/api/projects/watch/comments"
    prefs = {"discussion": True, "releases": True}
    assert c.get(url).json() == dict(discussion=False, releases=False, items=[])
    assert c.post(url, json=prefs).status_code == 403
    h = {"X-CSRF-Token": owner["csrf_token"]}
    assert c.post(url, json=prefs, headers=h).status_code == 204
    root = c.post(comments, headers=h, json={"body": "Ask"}).json()["id"]
    assert not c.get(url).json()["items"]
    c.cookies.clear()
    member = create_verified_content(c, content_fake_email, name="Follower")
    h = {"X-CSRF-Token": member["csrf_token"]}
    _ensure_creator(c, member["csrf_token"], slug="replier", display_name="Replier")
    assert c.post("/api/creators/watched/follow", headers=h).is_success
    assert c.post(url, json=prefs, headers=h).is_success
    c.post(comments, headers=h, json={"body": "Answer", "parent_id": root}).raise_for_status()
    c.cookies.clear()
    h = {"X-CSRF-Token": login_as(c, owner)["csrf_token"]}
    event, = c.get(url).json()["items"]
    read = f"{url}/{event['id']}/read"
    assert not event["seen"] and c.post(read).status_code == 403
    assert c.post(read, headers=h).status_code == 204
    assert c.get(url).json()["items"][0]["seen"]
    assert c.delete(f"{comments}/{root}", headers=h).is_success
    assert not c.get(url).json()["items"]
    c.patch("/api/projects/me/watch", json={"title": "New frame"}, headers=h).raise_for_status()
    c.cookies.clear()
    h = {"X-CSRF-Token": login_as(c, member)["csrf_token"]}
    assert c.post(read, headers=h).status_code == 404
    release, = c.get(url).json()["items"]
    assert release["version"] == 2
    assert c.post(url, headers=h, json=dict(prefs, releases=False)).is_success
    assert not c.get(url).json()["items"]


def test_contribution_filters_and_moderation(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Frame", slug="frame",
                                     creator_slug="maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    url = "/api/projects/frame/comments"
    for kind in ("suggestion", "correction", "translation"):
        data = {"body": "Proposed text", "kind": kind, "version": 1}
        root = c.post(url, headers=h, json=data).json()["id"]
        assert c.post(url, headers=h, json=dict(data, parent_id=root)).status_code == 422
        c.post(url, headers=h, json={"parent_id": root, "body": "Thanks"}).raise_for_status()
        item, = c.get(url, params={"kind": kind}).json()["threads"]
        assert item["kind"] == kind and item["replies"][0]["body"] == "Thanks"
    assert c.get(url + "?kind=other").status_code == 422
    assert c.delete(f"{url}/{root}", headers=h).is_success
    assert not c.get(url + "?kind=translation").json()["threads"]


def test_personal_export_and_scoped_clear(content_client, content_fake_email):
    c = content_client
    url = "/api/privacy/export"
    clear = "/api/privacy/clear-activity"
    owner, _ = _account_with_project(c, content_fake_email, title="Watch", slug="watch",
                                     creator_slug="watched", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    auth = {"password": owner["password"]}
    assert c.post(url, json=auth).status_code == 403
    assert c.post(clear, headers=h, json={"password": "wrong"}).status_code == 403
    response = c.post(url, headers=h, json=auth)
    assert "no-store" in response.headers["cache-control"]
    assert response.json()["projects"][0]["slug"] == "watch"
    assert not any(x in response.text for x in ("password", "token", "google_sub", "argon2"))
    c.cookies.clear()
    assert c.post(clear, json=auth).status_code == 401
    member = create_verified_content(c, content_fake_email)
    h = {"X-CSRF-Token": member["csrf_token"]}
    auth = {"password": member["password"]}
    c.post("/api/creators/watched/follow", headers=h).raise_for_status()
    data = c.post(url, headers=h, json=auth).json()
    assert data["following"] == ["watched"] and data["projects"] == []
    assert c.post(clear, headers=h, json={**auth, "user_id": 1}).status_code == 422
    assert c.post(clear, headers=h, json=auth).status_code == 204
    assert not c.post(url, headers=h, json=auth).json()["following"]
    assert c.get("/api/projects/watch").is_success


def test_activity_counts_only_current_public_work(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Frame", slug="frame",
                                     creator_slug="maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    path = "/api/projects/frame/comments"
    root = c.post(path, headers=h, json={"kind": "correction", "body": "Edit"}).json()["id"]
    c.post(path, headers=h, json={"parent_id": root, "body": "Reply"}).raise_for_status()
    url = "/api/workspace"
    assert c.get(url).json()["activity"] == dict(releases=1, threads=1, contributions=1, forks=0)
    c.delete(f"{path}/{root}", headers=h).raise_for_status()
    assert c.get(url).json()["activity"]["threads"] == 0
    c.patch("/api/projects/me/frame", headers=h, json={"visibility": "unlisted"}).raise_for_status()
    assert not any(c.get(url).json()["activity"].values())
    c.cookies.clear()
    assert c.get(url).status_code == 401
    create_verified_content(c, content_fake_email)
    assert not any(c.get(url).json()["activity"].values())


def test_hardware_bom_version_binding(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Desk lamp", slug="lamp",
                                     creator_slug="maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/lamp"
    part = dict(references="r1, R2", quantity=2, part="10k", dnp=True)
    board = dict(revision="A", pcb="lamp.kicad_pcb", target="LED board", firmware="v1",
                 documentation="Assembly notes", parts=[part])
    for invalid in (dict(board, parts=[part, part]), dict(board, parts=[dict(part, quantity=1)]),
                    dict(board, target=""), dict(board, storage_key="x"), dict(board, revision=" ")):
        assert c.patch(edit, headers=h, json={"hardware": invalid}).status_code == 422
    assert c.patch(edit, json={"hardware": board}).status_code == 403
    for unsafe in ("javascript:alert(1)", "http://example.org", "https://name@example.org/data"):
        assert c.patch(edit, headers=h, json={"hardware": dict(board, parts=[dict(part, datasheet=unsafe)])}).status_code == 422
    conflicting = dict(part, references="C1", quantity=1, lifecycle="obsolete")
    assert c.patch(edit, headers=h, json={"hardware": dict(board, parts=[part, conflicting])}).status_code == 422
    for revision in ("A", "B", "B"):
        part["lifecycle"] = "active" if revision == "A" else "obsolete"
        c.patch(edit, headers=h, json={"hardware": dict(board, revision=revision)}).raise_for_status()
    releases = c.get("/api/projects/lamp").json()["releases"]
    assert len(releases) == 3 and releases[2]["hardware"] is None
    assert [r["hardware"]["revision"] for r in releases[:2]] == ["B", "A"]
    assert [r["hardware"]["parts"][0]["lifecycle"] for r in releases[:2]] == ["obsolete", "active"]
    assert releases[1]["hardware"]["parts"][0]["references"] == "r1, R2"
    assert releases[1]["hardware"]["parts"][0]["dnp"] is True
    restore = edit + "/releases/2/restore?expected="
    assert c.post(restore + "2", headers=h).status_code == 409
    assert c.post(restore + "3", headers=h).json()["number"] == 4
    latest = c.get("/api/projects/lamp").json()
    assert latest["hardware"] == releases[1]["hardware"]
    assert latest["releases"][1:] == releases
    c.patch(edit, headers=h, json={"hardware": None}).raise_for_status()
    removed = c.get("/api/projects/lamp").json()
    assert removed["hardware"] is None and removed["releases"][1]["hardware"] == latest["hardware"]
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email)
    assert c.patch(edit, headers={"X-CSRF-Token": other["csrf_token"]},
                   json={"hardware": None}).status_code == 404


def test_optional_versioned_build_guide(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Tray", slug="tray",
                                     creator_slug="maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/tray"
    step = dict(title="Fit", text="Check the lid", tools="Ruler", minutes=2, safety="Round edges")
    guide = dict(level="beginner", steps=[step])
    for steps in ([], [dict(step, minutes=0)], [dict(step, text=" ")], [step]*41):
        assert c.patch(edit, headers=h, json={"guide": dict(guide, steps=steps)}).status_code == 422
    assert c.patch(edit, json={"guide": guide}).status_code == 403
    for title in ("Fit", "Measure"):
        step["title"] = title
        c.patch(edit, headers=h, json={"guide": guide}).raise_for_status()
    rows = c.get("/api/projects/tray").json()["releases"]
    assert not rows[2]["guide"] and not rows[0]["hardware"]
    assert [r["guide"]["steps"][0]["title"] for r in rows[:2]] == ["Measure", "Fit"]
    c.post(edit + "/releases/2/restore?expected=3", headers=h).raise_for_status()
    assert c.get("/api/projects/tray").json()["guide"] == rows[1]["guide"]
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email)
    assert c.patch(edit, headers={"X-CSRF-Token": other["csrf_token"]},
                   json={"guide": None}).status_code == 404


def test_component_discovery_visibility(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Lamp", slug="lamp",
                                     creator_slug="maker", visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/lamp"
    url = "/api/projects/components/search?q=demo"
    licenses = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    board = dict(revision="A", parts=[dict(references="R1", quantity=1, part="Demo-01")])

    def update(**changes):
        c.patch(edit, headers=h, json=changes).raise_for_status()

    update(hardware=board, license_id=licenses["CC BY 4.0"])
    assert not c.get(url).json()["items"]
    c.post(edit + "/publish", headers=h).raise_for_status()
    result = c.get(url)
    assert "no-store" in result.headers["cache-control"]
    assert result.json()["items"][0]["part"] == "Demo-01"
    for visibility in ("unlisted", "private"):
        update(visibility=visibility)
        assert not c.get(url).json()["items"]
    update(visibility="public")
    for terms in (None, licenses["Custom"]):
        update(license_id=terms)
        assert not c.get(url).json()["items"]
    update(license_id=licenses["CC BY-SA 4.0"])
    assert c.get(url).json()["items"][0]["license"] == "CC BY-SA 4.0"
    update(hardware=dict(board, revision="B", parts=[]))
    assert not c.get(url).json()["items"]


def test_private_studio_copy(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Box", slug="box",
                                     creator_slug="maker", visibility="public", status="published")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    public = "/api/projects/box"
    before = c.get(public).json()
    path = "/api/projects/me/box/studio"
    state = c.get(path)
    assert "no-store" in state.headers["cache-control"]
    part = dict(shape="block", width=25, depth=30, height=5, x=0, y=0, z=0, turn=0)
    payload = dict(state.json(), assembly=dict(version=1, parts=[part]))
    assert c.post(path, json=payload).status_code == 403
    for data in (dict(version=2, parts=[part]), dict(version=1, parts=[part]*9),
                 dict(version=1, parts=[dict(part, height=0)]),
                 dict(version=1, parts=[dict(part, script="unsupported")])):
        assert c.post(path, json=dict(payload, assembly=data), headers=h).status_code == 422
    assert c.post(path, json=payload, headers=h).json() == {"revision": 1}
    assert c.post(path, json=payload, headers=h).status_code == 409
    assert c.get(public).json() == before
    assert c.get(path).json()["assembly"] == payload["assembly"]
    assert c.post(path.replace("/studio", "/assets"), headers=h,
                  data={"studio_project_id": payload["project_id"]},
                  files={"file": ("box.stl", b"fixture")}).status_code == 409
    assert c.post(path, json=dict(payload, revision=1, assembly=None), headers=h).is_success
    assert c.get(path).json()["assembly"] is None
    c.cookies.clear()
    assert c.get(path).status_code == 401
    other = create_verified_content(c, content_fake_email)
    assert c.get(path).status_code == 404
    assert c.post(path, json=payload, headers={"X-CSRF-Token": other["csrf_token"]}).status_code == 404


def test_learn_uses_current_public_release_only(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_with_project(c, content_fake_email, title="Tray", slug="tray",
                                     creator_slug="maker", visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/tray"
    url = "/api/projects/guides/search"
    step = dict(title="Fit", text="Check", tools="Ruler", minutes=3, safety="Author note")
    guide = dict(level="beginner", steps=[step, step])
    c.patch(edit, headers=h, json={"guide": guide}).raise_for_status()
    assert not c.get(url).json()["items"]
    c.post(edit + "/publish", headers=h).raise_for_status()
    response = c.get(url+"?q=tra&level=beginner")
    assert "no-store" in response.headers["cache-control"]
    item, = response.json()["items"]
    assert item["minutes"] == 6 and item["tools"] == ["Ruler"] and item["safety"]
    assert item["version"] == 1 and "Author note" not in response.text
    assert not c.get(url+"?level=advanced").json()["items"]
    assert not c.get(url+"?q=%25").json()["items"]
    assert c.get(url+"?level=invalid").status_code == 422
    c.patch(edit, headers=h, json={"guide": dict(guide, revision="B")}).raise_for_status()
    current, = c.get(url).json()["items"]
    assert current["version"] == 2 and current["mismatch"]
    for deprecated in [True, False]:
        c.patch(edit+"/releases/2/notice", headers=h, json={"deprecated": deprecated}).raise_for_status()
        assert bool(c.get(url).json()["items"]) != deprecated
    for visibility in ("unlisted", "private"):
        c.patch(edit, headers=h, json={"visibility": visibility}).raise_for_status()
        assert not c.get(url).json()["items"]
