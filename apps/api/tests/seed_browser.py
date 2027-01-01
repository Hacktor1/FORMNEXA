"""Build one disposable browser fixture via the normal owner API."""
import json
import os
import secrets
from pathlib import Path
import struct


def triangle() -> bytes:
    positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    scene = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(positions)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(positions)}],
        "accessors": [{
            "bufferView": 0, "componentType": 5126, "count": 3,
            "type": "VEC3", "min": [0, 0, 0], "max": [1, 1, 0],
        }],
    }
    data = json.dumps(scene, separators=(",", ":")).encode()
    data += b" " * (-len(data) % 4)
    chunks = struct.pack("<I4s", len(data), b"JSON") + data
    chunks += struct.pack("<I4s", len(positions), b"BIN\0") + positions
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def seed():
    root = Path(os.environ["RUNNER_TEMP"]).resolve() / "fnx-browser"
    required = {
        "APP_ENV": "test",
        "DATABASE_URL": f"sqlite:///{root}/browser.db",
        "FORMNEXA_ASSET_STORAGE_ROOT": str(root / "assets"),
        "FORMNEXA_SCANNER_BACKEND": "fake",
        "FORMNEXA_SCAN_MODE": "sync",
        "FORMNEXA_SCAN_WORKER_ENABLED": "false",
        "E2E_GLB_MODEL": "browser-triangle",
    }
    if any(os.environ.get(k) != v for k, v in required.items()):
        raise RuntimeError("Requires a dedicated browser test database and storage")

    from fastapi.testclient import TestClient
    from app.main import app
    from app.services.email import get_email_sender
    from content_helpers import ContentFakeEmailSender, content_headers
    from content_helpers import create_verified_content, create_creator_via_api, create_project_via_api
    from test_project_assets import _upload as upload_asset, _stl_ascii
    from test_model_files import _maker, _create_model, _upload

    sender = ContentFakeEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    slug = required["E2E_GLB_MODEL"]
    data = triangle()
    with TestClient(app) as client:
        owner = _maker(client, sender, slug="browser-maker", display_name="Browser Maker")
        _create_model(client, owner, title="Browser Triangle", slug=slug)
        upload = _upload(client, owner, slug, "triangle.glb", data)
        upload.raise_for_status()
        client.post(
            f"/api/models/me/{slug}/publish",
            json={"visibility": "public"},
            headers=content_headers(owner["csrf_token"]),
        ).raise_for_status()
        catalog = client.get("/api/projects/catalog").json()
        terms = next(item for item in catalog["licenses"] if item["name"] == "CC BY-SA 4.0")
        headers = content_headers(owner["csrf_token"])
        create_project_via_api(client, owner["csrf_token"], title="First frame",
                               slug="browser-frame", license_id=terms["id"]).raise_for_status()
        edit = "/api/projects/me/browser-frame"
        client.patch(edit, json={"visibility": "public"}, headers=headers).raise_for_status()
        upload_asset(client, owner, "browser-frame", "base.stl", _stl_ascii()).raise_for_status()
        client.post(edit + "/publish", headers=headers).raise_for_status()
        upload_asset(client, owner, "browser-frame", "bracket.glb", data).raise_for_status()
        client.patch(edit, json={"title": "Second frame"}, headers=headers).raise_for_status()
        client.cookies.clear()
        guest = create_verified_content(client, sender, password=secrets.token_urlsafe(32) + "4!Ab")
        create_creator_via_api(client, guest["csrf_token"], slug="frame-maker",
                               display_name="Frame Maker").raise_for_status()
        fd = os.open(root / "maker.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump({key: guest[key] for key in ("email", "password")}, stream)
    (root / "expected.glb").write_bytes(data)


if __name__ == "__main__":
    seed()
