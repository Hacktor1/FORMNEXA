"""Model API endpoint tests (search/filter, pagination, detail)."""
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func

from app.db.models import Author, Category, License, Model, ModelFile
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


@pytest.fixture
def private_model():
    """Create a private model in the shared test database and clean it up."""
    slug = f"private-{uuid.uuid4().hex[:16]}"
    with SessionLocal() as db:
        author = db.query(Author).first()
        category = db.query(Category).filter(Category.slug == "robotics").first()
        license_ = db.query(License).first()
        next_id = db.query(func.max(Model.id)).scalar() or 0
        db.add(
            Model(
                id=next_id + 1,
                slug=slug,
                title="Soukromý model",
                description="Soukromý popis, který nesmí uniknout.",
                category_id=category.id,
                author_id=author.id,
                license_id=license_.id,
                visibility="private",
            )
        )
        db.commit()
    try:
        yield slug
    finally:
        with SessionLocal() as db:
            db.query(Model).filter(Model.slug == slug).delete()
            db.commit()


def test_public_list_excludes_private_models(private_model):
    response = client.get("/api/models", params={"q": private_model})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["count"] == 0
    assert body["models"] == []


def test_public_list_keeps_public_models_visible_with_private_present(private_model):
    response = client.get("/api/models")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 4
    slugs = {model["slug"] for model in body["models"]}
    assert "starter-robot-arm" in slugs
    assert private_model not in slugs


def test_private_model_detail_returns_404(private_model):
    response = client.get(f"/api/models/{private_model}")

    assert response.status_code == 404


def test_pagination_and_total_count_only_public_models(private_model):
    first = client.get("/api/models", params={"limit": 2, "offset": 0}).json()
    last = client.get("/api/models", params={"limit": 2, "offset": 4}).json()

    assert first["total"] == 4
    assert first["count"] == 2
    assert last["total"] == 4
    assert last["count"] == 0
    assert last["models"] == []
    assert private_model not in {model["slug"] for page in (first, last) for model in page["models"]}


def test_models_endpoint_returns_seeded_models():
    response = client.get("/api/models")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 4
    assert body["total"] == 4
    slugs = {model["slug"] for model in body["models"]}
    assert "starter-robot-arm" in slugs
    assert "smart-lock" in slugs


def test_models_response_includes_card_metadata():
    body = client.get("/api/models").json()
    model = next(
        item for item in body["models"] if item["slug"] == "starter-robot-arm"
    )

    assert model["author"] == "Formnex Labs"
    assert model["license"]["name"] == "Custom"
    assert model["thumbnail"] == "https://cdn.formnexa.dev/thumbs/starter-robot-arm.jpg"
    assert model["preview_file"]


def test_models_search_by_title_slug_and_description():
    response = client.get("/api/models", params={"q": "rack"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["total"] == 1
    assert body["models"][0]["slug"] == "modular-rack"


def test_models_search_is_case_insensitive():
    response = client.get("/api/models", params={"q": "ROBOT"})

    assert response.status_code == 200
    slugs = {model["slug"] for model in response.json()["models"]}
    assert "starter-robot-arm" in slugs


def test_models_filter_by_category_slug():
    response = client.get("/api/models", params={"category": "robotics"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["total"] == 1
    assert body["models"][0]["slug"] == "modular-rack"
    assert body["models"][0]["category"] == "robotics"


def test_models_search_and_category_combine():
    response = client.get(
        "/api/models", params={"q": "calculator", "category": "robotics"}
    )

    # The calculator is in the workshop category, so the combination is empty.
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert body["total"] == 0


def test_models_pagination_returns_total_and_stable_pages():
    first = client.get("/api/models", params={"limit": 2, "offset": 0}).json()
    second = client.get("/api/models", params={"limit": 2, "offset": 2}).json()

    assert first["total"] == 4
    assert first["count"] == 2
    assert first["limit"] == 2
    assert first["offset"] == 0
    assert second["total"] == 4
    assert second["count"] == 2
    assert second["limit"] == 2
    assert second["offset"] == 2

    first_slugs = {model["slug"] for model in first["models"]}
    second_slugs = {model["slug"] for model in second["models"]}
    assert first_slugs.isdisjoint(second_slugs)
    assert len(first_slugs | second_slugs) == 4


def test_models_offset_beyond_total_returns_empty_page():
    body = client.get("/api/models", params={"limit": 2, "offset": 10}).json()

    assert body["total"] == 4
    assert body["count"] == 0
    assert body["models"] == []


def test_models_rejects_invalid_limit_and_offset():
    assert client.get("/api/models", params={"limit": 0}).status_code == 422
    assert client.get("/api/models", params={"limit": 501}).status_code == 422
    assert client.get("/api/models", params={"offset": -1}).status_code == 422


def test_model_detail_returns_metadata():
    response = client.get("/api/models/starter-robot-arm")

    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "starter-robot-arm"
    assert body["author"] == "Formnex Labs"
    assert body["license"]["name"] == "Custom"
    assert body["description"]
    assert body["thumbnail"] == "https://cdn.formnexa.dev/thumbs/starter-robot-arm.jpg"
    assert body["files"] == []
    assert body["preview3d"]["url"] is None
    assert "glb" in body["preview3d"]["supported_formats"]
    assert body["visibility"] == "public"


def test_model_detail_returns_404_for_unknown_slug():
    response = client.get("/api/models/does-not-exist")

    assert response.status_code == 404


def test_model_detail_returns_file_metadata_without_storage_path():
    with SessionLocal() as db:
        model = db.query(Model).filter(Model.slug == "starter-robot-arm").one()
        db.add(
            ModelFile(
                id=1,
                model_id=model.id,
                filename="robot-arm.glb",
                format="glb",
                size=2048,
                storage_path="private/robot-arm.glb",
                storage_key="ab/" + "0" * 32 + ".glb",
                checksum="0" * 64,
                # Simulate a pre-existing file that was rescanned after the
                # migration; the migration itself never marks it clean.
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

    response = client.get("/api/models/starter-robot-arm")

    assert response.status_code == 200
    body = response.json()
    assert len(body["files"]) == 1
    assert body["files"][0]["filename"] == "robot-arm.glb"
    assert body["files"][0]["format"] == "glb"
    assert body["files"][0]["size"] == 2048
    assert "storage_path" not in body["files"][0]
    assert body["preview3d"]["format"] == "glb"
    assert body["preview3d"]["url"] == "/api/models/starter-robot-arm/files/1/preview"