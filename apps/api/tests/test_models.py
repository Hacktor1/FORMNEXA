"""Model API endpoint tests (search/filter)."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_models_endpoint_returns_seeded_models():
    response = client.get("/api/models")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 4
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
    assert body["models"][0]["slug"] == "modular-rack"
    assert body["models"][0]["category"] == "robotics"


def test_models_search_and_category_combine():
    response = client.get(
        "/api/models", params={"q": "calculator", "category": "robotics"}
    )

    # The calculator is in the workshop category, so the combination is empty.
    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_models_rejects_invalid_limit():
    response = client.get("/api/models", params={"limit": 0})
    assert response.status_code == 422