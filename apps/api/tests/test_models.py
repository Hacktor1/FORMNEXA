"""Model API endpoint tests (search/filter, pagination, detail)."""
from fastapi.testclient import TestClient

from app.db.models import Model, ModelFile
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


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
                checksum="0" * 64,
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
    assert body["preview3d"]["url"] is None