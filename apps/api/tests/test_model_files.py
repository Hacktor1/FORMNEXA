"""PHASE 1.8B real model upload, validation, quota, primary and delivery tests."""
from __future__ import annotations

import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.db.models import Model, ModelFile
from app.db.session import SessionLocal
from content_helpers import (
    ContentFakeEmailSender,
    create_creator_via_api,
    create_verified_content,
    content_headers,
)

PASSWORD = "Correct-Horse-42-Battery!"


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
    slug: str,
) -> Any:
    response = client.post(
        "/api/models/me",
        json={"title": title, "slug": slug, "description": f"Model {slug}."},
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 201, response.text
    return response


def _upload(
    client: TestClient,
    account: dict[str, str],
    slug: str,
    filename: str,
    data: bytes,
    *,
    purpose: str = "primary",
    content_type: str = "application/octet-stream",
):
    return client.post(
        f"/api/models/me/{slug}/files?purpose={purpose}",
        files={"file": (filename, data, content_type)},
        headers=content_headers(account["csrf_token"]),
    )


def _glb() -> bytes:
    import struct

    document = {
        "asset": {"version": "2"},
        "scenes": [{"nodes": []}],
        "nodes": [],
        "scene": 0,
    }
    js = json.dumps(document, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    binary = b"\x00" * 8
    total = 12 + 8 + len(js) + 8 + len(binary)
    return (
        b"glTF"
        + struct.pack("<I", 2)
        + struct.pack("<I", total)
        + struct.pack("<I", len(js))
        + b"JSON"
        + js
        + struct.pack("<I", len(binary))
        + b"BIN\0"
        + binary
    )


def _stl_binary() -> bytes:
    import struct

    return b"\0" * 80 + struct.pack("<I", 1) + b"\0" * 50


def _stl_ascii() -> bytes:
    return b"""solid test
facet normal 0 0 1
  outer loop
    vertex 0 0 0
    vertex 1 0 0
    vertex 0 1 0
  endfacet
endsolid test
"""


def _3mf() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?><Types/>',
        )
        archive.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?><Relationships/>',
        )
        archive.writestr(
            "3D/3dmodel.model",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            "<resources></resources></model>",
        )
    return buffer.getvalue()


def _valid_model(fmt: str) -> bytes:
    return {"glb": _glb(), "stl": _stl_binary(), "3mf": _3mf()}[fmt]


def _storage_files() -> list[Path]:
    root = Path(__import__("os").environ["FORMNEXA_ASSET_STORAGE_ROOT"])
    return [path for path in root.rglob("*") if path.is_file()]


def _model_by_slug(slug: str) -> Model:
    with SessionLocal() as db:
        model = db.scalar(select(Model).where(Model.slug == slug))
        assert model is not None
        return model


def _files(slug: str) -> list[ModelFile]:
    with SessionLocal() as db:
        model = _model_by_slug(slug)
        return list(
            db.query(ModelFile)
            .filter(ModelFile.model_id == model.id)
            .order_by(ModelFile.id)
            .all()
        )


def _set_state(slug: str, *, status: str, visibility: str) -> None:
    with SessionLocal() as db:
        db.execute(
            update(Model)
            .where(Model.slug == slug)
            .values(status=status, visibility=visibility)
        )
        db.commit()


def _public_clean(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            assert key not in {
                "storage_key",
                "storage_path",
                "checksum",
                "sha256",
                "owner_user_id",
            }
            _public_clean(item)
    elif isinstance(value, list):
        for item in value:
            _public_clean(item)


def test_anonymous_upload_is_401(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="anon-maker",
        display_name="Anon Maker",
    )
    _create_model(content_client, account, title="Anon Model", slug="anon-model")
    content_client.cookies.clear()
    response = content_client.post(
        "/api/models/me/anon-model/files",
        files={"file": ("part.stl", _stl_ascii(), "model/stl")},
    )
    assert response.status_code == 401


def test_upload_without_creator_profile_is_409(
    content_client, content_fake_email
):
    account = create_verified_content(content_client, content_fake_email)
    response = content_client.post(
        "/api/models/me",
        json={"title": "No Creator", "slug": "no-creator-model"},
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 409
    assert "creator" in response.json()["detail"].lower()


def test_csrf_required_for_upload_and_delete(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="csrf-files",
        display_name="CSRF Files",
    )
    _create_model(content_client, account, title="CSRF Files", slug="csrf-files")
    assert (
        content_client.post(
            "/api/models/me/csrf-files/files",
            files={"file": ("part.stl", _stl_ascii(), "model/stl")},
        ).status_code
        == 403
    )
    uploaded = _upload(content_client, account, "csrf-files", "part.stl", _stl_ascii())
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][-1]["id"]
    assert (
        content_client.delete(
            f"/api/models/me/csrf-files/files/{file_id}"
        ).status_code
        == 403
    )


def test_cross_owner_upload_read_delete_and_download_return_404(
    content_client, content_fake_email
):
    owner = _maker(
        content_client,
        content_fake_email,
        slug="owner-files",
        display_name="Owner Files",
    )
    _create_model(content_client, owner, title="Owner Files", slug="owner-files")
    uploaded = _upload(content_client, owner, "owner-files", "part.stl", _stl_ascii())
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]

    other = _maker(
        content_client,
        content_fake_email,
        slug="other-files",
        display_name="Other Files",
    )
    assert (
        content_client.post(
            "/api/models/me/owner-files/files",
            files={"file": ("other.stl", _stl_ascii(), "model/stl")},
            headers=content_headers(other["csrf_token"]),
        ).status_code
        == 404
    )
    assert content_client.get("/api/models/me/owner-files/files").status_code == 404
    assert content_client.get(
        f"/api/models/me/owner-files/files/{file_id}/download"
    ).status_code == 404
    assert content_client.delete(
        f"/api/models/me/owner-files/files/{file_id}",
        headers=content_headers(other["csrf_token"]),
    ).status_code == 404


def test_valid_stl_3mf_glb_upload_and_download(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="formats-maker",
        display_name="Formats Maker",
    )
    _create_model(content_client, account, title="Formats", slug="formats")
    expected_mime = {
        "stl": "model/stl",
        "3mf": "model/3mf",
        "glb": "model/gltf-binary",
    }
    for fmt in ("stl", "3mf", "glb"):
        data = _valid_model(fmt)
        uploaded = _upload(
            content_client,
            account,
            "formats",
            f"part.{fmt}",
            data,
        )
        assert uploaded.status_code == 201, uploaded.text
        file = uploaded.json()["files"][-1]
        assert file["format"] == fmt
        assert file["mime_type"] == expected_mime[fmt]
        assert file["size"] == len(data)
        assert file["filename"] == f"part.{fmt}"
        download = content_client.get(
            f"/api/models/me/formats/files/{file['id']}/download"
        )
        assert download.status_code == 200
        assert download.content == data
        assert download.headers["content-type"] == expected_mime[fmt]
        assert "attachment" in download.headers["content-disposition"]


def test_fake_extension_or_content_is_rejected(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="bad-content",
        display_name="Bad Content",
    )
    _create_model(content_client, account, title="Bad Content", slug="bad-content")
    fake_glb = _upload(
        content_client,
        account,
        "bad-content",
        "fake.glb",
        b"\x89PNG\r\n\x1a\n" + b"not a glb",
    )
    assert fake_glb.status_code == 422
    assert "content" in fake_glb.json()["detail"].lower() or "glb" in fake_glb.json()[
        "detail"
    ].lower()
    corrupt_stl = _upload(
        content_client,
        account,
        "bad-content",
        "broken.stl",
        b"solid broken\n only text\n",
    )
    assert corrupt_stl.status_code == 422
    empty = _upload(content_client, account, "bad-content", "empty.stl", b"")
    assert empty.status_code == 422
    traversal = _upload(
        content_client,
        account,
        "bad-content",
        "../../evil.stl",
        _stl_ascii(),
    )
    assert traversal.status_code == 422


def test_size_limit_is_enforced_while_uploading(
    content_client, content_fake_email, monkeypatch
):
    from app.core.config import settings

    account = _maker(
        content_client,
        content_fake_email,
        slug="limit-maker",
        display_name="Limit Maker",
    )
    _create_model(content_client, account, title="Limit", slug="limit")
    monkeypatch.setattr(settings, "model_max_file_bytes", 64)
    too_big = _upload(content_client, account, "limit", "big.stl", _stl_ascii())
    assert too_big.status_code == 413
    assert _storage_files() == []


def test_account_quota_is_enforced_and_leaves_no_blob(
    content_client, content_fake_email, monkeypatch
):
    from app.core.config import settings

    account = _maker(
        content_client,
        content_fake_email,
        slug="quota-maker",
        display_name="Quota Maker",
    )
    _create_model(content_client, account, title="Quota", slug="quota")
    first = _upload(content_client, account, "quota", "first.stl", _stl_ascii())
    assert first.status_code == 201, first.text
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(_stl_ascii()) + 1)
    second = _upload(content_client, account, "quota", "second.stl", _stl_ascii())
    assert second.status_code == 403
    assert "quota" in second.json()["detail"].lower()
    assert len(_storage_files()) == 1


def test_primary_swap_leaves_one_current_primary(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="swap-maker",
        display_name="Swap Maker",
    )
    _create_model(content_client, account, title="Swap", slug="swap")
    first = _upload(content_client, account, "swap", "first.stl", _stl_ascii())
    assert first.status_code == 201, first.text
    first_id = first.json()["files"][0]["id"]
    second = _upload(content_client, account, "swap", "second.stl", _stl_ascii())
    assert second.status_code == 201, second.text
    second_id = second.json()["files"][-1]["id"]

    listing = content_client.get("/api/models/me/swap/files")
    assert listing.status_code == 200
    files = listing.json()
    assert len(files) == 2
    assert sum(1 for file in files if file["purpose"] == "primary" and file["is_current"]) == 1
    assert next(file for file in files if file["id"] == first_id)["is_current"] is False
    assert next(file for file in files if file["id"] == second_id)["is_current"] is True

    current = content_client.get(
        f"/api/models/me/swap/files/{second_id}/download"
    )
    assert current.status_code == 200
    assert current.content == _stl_ascii()
    old = content_client.get(f"/api/models/me/swap/files/{first_id}/download")
    assert old.status_code == 200
    assert old.content == _stl_ascii()


def test_deleting_last_primary_draft_and_revokes_public(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="delete-last",
        display_name="Delete Last",
    )
    _create_model(content_client, account, title="Delete Last", slug="delete-last")
    uploaded = _upload(content_client, account, "delete-last", "part.stl", _stl_ascii())
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]
    published = content_client.post(
        "/api/models/me/delete-last/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text
    assert content_client.get("/api/models/delete-last").status_code == 200

    deleted = content_client.delete(
        f"/api/models/me/delete-last/files/{file_id}",
        headers=content_headers(account["csrf_token"]),
    )
    assert deleted.status_code == 204
    assert content_client.get("/api/models/delete-last").status_code == 404
    assert content_client.get(
        f"/api/models/me/delete-last/files/{file_id}/download"
    ).status_code == 404
    owner = content_client.get("/api/models/me/delete-last")
    assert owner.status_code == 200
    assert owner.json()["status"] == "draft"
    assert owner.json()["visibility"] == "private"
    assert owner.json()["files"] == []


def test_publish_requires_current_primary_and_each_format_works(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="publish-maker",
        display_name="Publish Maker",
    )
    _create_model(content_client, account, title="Publish", slug="publish")
    no_file = content_client.post(
        "/api/models/me/publish/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert no_file.status_code == 409

    for fmt in ("stl", "3mf", "glb"):
        slug = f"publish-{fmt}"
        _create_model(content_client, account, title=f"Publish {fmt}", slug=slug)
        data = _valid_model(fmt)
        uploaded = _upload(content_client, account, slug, f"part.{fmt}", data)
        assert uploaded.status_code == 201, uploaded.text
        published = content_client.post(
            f"/api/models/me/{slug}/publish",
            json={"visibility": "public"},
            headers=content_headers(account["csrf_token"]),
        )
        assert published.status_code == 200, published.text
        public = content_client.get(f"/api/models/{slug}")
        assert public.status_code == 200, public.text
        assert public.json()["status"] == "published"
        _public_clean(public.json())
        file = public.json()["files"][0]
        assert file["filename"] == f"part.{fmt}"
        assert file["download_url"].endswith("/download")
        if fmt == "glb":
            preview = content_client.get(f"/api/models/{slug}/files/{file['id']}/preview")
            assert preview.status_code == 200
            assert preview.content == data
        else:
            preview = content_client.get(f"/api/models/{slug}/files/{file['id']}/preview")
            assert preview.status_code == 404
        download = content_client.get(f"/api/models/{slug}/files/{file['id']}/download")
        assert download.status_code == 200
        assert download.content == data


def test_public_dto_never_exposes_storage_paths_or_checksums(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="dto-files",
        display_name="DTO Files",
    )
    _create_model(content_client, account, title="DTO Files", slug="dto-files")
    uploaded = _upload(content_client, account, "dto-files", "part.glb", _glb())
    assert uploaded.status_code == 201, uploaded.text
    content_client.post(
        "/api/models/me/dto-files/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    public = content_client.get("/api/models/dto-files").json()
    _public_clean(public)
    assert "storage_key" not in json.dumps(public)
    assert "checksum" not in json.dumps(public)
    assert "model/gltf-binary" not in json.dumps(public)


def test_unlisted_is_public_but_private_and_draft_are_not(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="visibility-maker",
        display_name="Visibility Maker",
    )
    _create_model(content_client, account, title="Visibility", slug="visibility")
    _upload(content_client, account, "visibility", "part.stl", _stl_ascii())
    content_client.post(
        "/api/models/me/visibility/publish",
        json={"visibility": "unlisted"},
        headers=content_headers(account["csrf_token"]),
    )
    assert content_client.get("/api/models/visibility").status_code == 200

    content_client.post(
        "/api/models/me/visibility/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    assert content_client.get("/api/models/visibility").status_code == 404


def test_uploading_source_and_preview_keeps_primary_semantics(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="roles-maker",
        display_name="Roles Maker",
    )
    _create_model(content_client, account, title="Roles", slug="roles")
    primary = _upload(content_client, account, "roles", "model.stl", _stl_ascii())
    assert primary.status_code == 201
    source = _upload(
        content_client,
        account,
        "roles",
        "source.3mf",
        _3mf(),
        purpose="source",
    )
    assert source.status_code == 201, source.text
    preview = _upload(
        content_client,
        account,
        "roles",
        "preview.glb",
        _glb(),
        purpose="preview",
    )
    assert preview.status_code == 201, preview.text
    files = content_client.get("/api/models/me/roles/files").json()
    assert len(files) == 3
    assert sum(1 for file in files if file["purpose"] == "primary" and file["is_current"]) == 1
    assert {file["purpose"] for file in files} == {"primary", "source", "preview"}


def test_database_rollback_removes_uploaded_blob(
    content_client, content_fake_email, monkeypatch
):
    import app.services.model_files as model_files

    account = _maker(
        content_client,
        content_fake_email,
        slug="rollback-maker",
        display_name="Rollback Maker",
    )
    _create_model(content_client, account, title="Rollback", slug="rollback")

    class Boom:
        def __init__(self, **kwargs):
            raise RuntimeError("simulated DB failure")

    monkeypatch.setattr(model_files, "ModelFile", Boom)
    with pytest.raises(RuntimeError, match="simulated DB failure"):
        _upload(content_client, account, "rollback", "part.stl", _stl_ascii())
    assert _storage_files() == []


def test_preview_endpoint_only_for_glb_and_owner_download(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="preview-maker",
        display_name="Preview Maker",
    )
    _create_model(content_client, account, title="Preview", slug="preview")
    stl = _upload(content_client, account, "preview", "model.stl", _stl_ascii())
    glb = _upload(content_client, account, "preview", "model.glb", _glb())
    assert stl.status_code == 201
    assert glb.status_code == 201
    stl_id = stl.json()["files"][0]["id"]
    glb_id = next(
        file["id"]
        for file in glb.json()["files"]
        if file["format"] == "glb"
    )
    assert (
        content_client.get(
            f"/api/models/me/preview/files/{stl_id}/preview"
        ).status_code
        == 404
    )
    assert (
        content_client.get(
            f"/api/models/me/preview/files/{glb_id}/preview"
        ).status_code
        == 200
    )

def _append_zip_entry(data: bytes, name: str, payload: bytes) -> bytes:
    buffer = io.BytesIO(data)
    with zipfile.ZipFile(buffer, "a") as archive:
        archive.writestr(name, payload)
    return buffer.getvalue()


def test_content_type_is_ignored_and_mime_comes_from_content(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="mime-maker",
        display_name="MIME Maker",
    )
    _create_model(content_client, account, title="MIME", slug="mime")

    stl = _upload(
        content_client,
        account,
        "mime",
        "model.stl",
        _stl_ascii(),
        content_type="image/png",
    )
    assert stl.status_code == 201, stl.text
    assert stl.json()["files"][-1]["mime_type"] == "model/stl"

    glb = _upload(
        content_client,
        account,
        "mime",
        "model.glb",
        _glb(),
        content_type="text/plain",
    )
    assert glb.status_code == 201, glb.text
    glb_file = glb.json()["files"][-1]
    assert glb_file["mime_type"] == "model/gltf-binary"
    assert glb_file["format"] == "glb"

    download = content_client.get(
        f"/api/models/me/mime/files/{glb_file['id']}/download"
    )
    assert download.status_code == 200
    assert download.headers["content-type"] == "model/gltf-binary"


def test_private_draft_and_published_unlisted_file_access(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="visibility-files",
        display_name="Visibility Files",
    )
    _create_model(
        content_client, account, title="Visibility Files", slug="visibility-files"
    )
    uploaded = _upload(
        content_client, account, "visibility-files", "part.stl", _stl_ascii()
    )
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]

    assert content_client.get("/api/models/visibility-files").status_code == 404
    assert (
        content_client.get(
            f"/api/models/visibility-files/files/{file_id}/download"
        ).status_code
        == 404
    )
    assert (
        content_client.get(
            f"/api/models/visibility-files/files/{file_id}/preview"
        ).status_code
        == 404
    )

    published = content_client.post(
        "/api/models/me/visibility-files/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text
    public = content_client.get(
        f"/api/models/visibility-files/files/{file_id}/download"
    )
    assert public.status_code == 200
    assert public.content == _stl_ascii()

    content_client.post(
        "/api/models/me/visibility-files/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    unlisted = content_client.post(
        "/api/models/me/visibility-files/publish",
        json={"visibility": "unlisted"},
        headers=content_headers(account["csrf_token"]),
    )
    assert unlisted.status_code == 200, unlisted.text
    listing = content_client.get("/api/models").json()
    assert "visibility-files" not in {model["slug"] for model in listing["models"]}
    direct = content_client.get("/api/models/visibility-files")
    assert direct.status_code == 200
    assert (
        content_client.get(
            f"/api/models/visibility-files/files/{file_id}/download"
        ).status_code
        == 200
    )

    content_client.post(
        "/api/models/me/visibility-files/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    assert content_client.get("/api/models/visibility-files").status_code == 404
    assert (
        content_client.get(
            f"/api/models/visibility-files/files/{file_id}/download"
        ).status_code
        == 404
    )
    owner_download = content_client.get(
        f"/api/models/me/visibility-files/files/{file_id}/download"
    )
    assert owner_download.status_code == 200
    assert owner_download.content == _stl_ascii()


def test_public_detail_exposes_safe_preview_and_download_urls(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="public-glb-maker",
        display_name="Public GLB Maker",
    )
    _create_model(
        content_client,
        account,
        title="Public GLB",
        slug="public-glb",
    )
    uploaded = _upload(
        content_client, account, "public-glb", "model.glb", _glb()
    )
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]

    published = content_client.post(
        "/api/models/me/public-glb/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text

    public = content_client.get("/api/models/public-glb")
    assert public.status_code == 200, public.text
    body = public.json()
    assert body["preview3d"]["url"].endswith(f"/files/{file_id}/preview")
    assert body["author_slug"] == "public-glb-maker"
    assert body["files"][0]["download_url"].endswith(f"/files/{file_id}/download")
    assert body["files"][0]["preview_url"].endswith(f"/files/{file_id}/preview")
    assert "storage_key" not in json.dumps(body)

    preview = content_client.get(
        f"/api/models/public-glb/files/{file_id}/preview"
    )
    assert preview.status_code == 200
    assert preview.content == _glb()

    download = content_client.get(
        f"/api/models/public-glb/files/{file_id}/download"
    )
    assert download.status_code == 200
    assert download.content == _glb()

    listing = content_client.get("/api/models", params={"q": "public-glb"})
    assert listing.status_code == 200
    assert listing.json()["models"][0]["author_slug"] == "public-glb-maker"


def test_public_model_without_preview_still_downloads(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="public-stl-maker",
        display_name="Public STL Maker",
    )
    _create_model(
        content_client,
        account,
        title="Public STL",
        slug="public-stl",
    )
    uploaded = _upload(
        content_client, account, "public-stl", "model.stl", _stl_ascii()
    )
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]

    published = content_client.post(
        "/api/models/me/public-stl/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text

    public = content_client.get("/api/models/public-stl")
    assert public.status_code == 200, public.text
    assert public.json()["preview3d"]["url"] is None
    assert public.json()["preview3d"]["format"] is None
    assert public.json()["files"][0]["download_url"].endswith(
        f"/files/{file_id}/download"
    )
    assert public.json()["files"][0]["preview_url"] is None

    download = content_client.get(
        f"/api/models/public-stl/files/{file_id}/download"
    )
    assert download.status_code == 200
    assert download.content == _stl_ascii()
    preview = content_client.get(
        f"/api/models/public-stl/files/{file_id}/preview"
    )
    assert preview.status_code == 404


def test_unpublish_revokes_public_preview_and_download(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="revoke-files-maker",
        display_name="Revoke Files Maker",
    )
    _create_model(
        content_client,
        account,
        title="Revoke Files",
        slug="revoke-files",
    )
    uploaded = _upload(
        content_client, account, "revoke-files", "model.glb", _glb()
    )
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["files"][0]["id"]

    published = content_client.post(
        "/api/models/me/revoke-files/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text

    assert (
        content_client.get(
            f"/api/models/revoke-files/files/{file_id}/preview"
        ).status_code
        == 200
    )
    assert (
        content_client.get(
            f"/api/models/revoke-files/files/{file_id}/download"
        ).status_code
        == 200
    )

    unpublished = content_client.post(
        "/api/models/me/revoke-files/unpublish",
        headers=content_headers(account["csrf_token"]),
    )
    assert unpublished.status_code == 200, unpublished.text

    assert content_client.get("/api/models/revoke-files").status_code == 404
    assert (
        content_client.get(
            f"/api/models/revoke-files/files/{file_id}/preview"
        ).status_code
        == 404
    )
    assert (
        content_client.get(
            f"/api/models/revoke-files/files/{file_id}/download"
        ).status_code
        == 404
    )
    listing = content_client.get("/api/models").json()
    assert all(model["slug"] != "revoke-files" for model in listing["models"])

    owner_download = content_client.get(
        f"/api/models/me/revoke-files/files/{file_id}/download"
    )
    assert owner_download.status_code == 200
    assert owner_download.content == _glb()


def test_deleting_non_primary_keeps_published_model(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="delete-source",
        display_name="Delete Source",
    )
    _create_model(content_client, account, title="Delete Source", slug="delete-source")
    primary = _upload(
        content_client, account, "delete-source", "model.stl", _stl_ascii()
    )
    assert primary.status_code == 201, primary.text
    source = _upload(
        content_client,
        account,
        "delete-source",
        "source.3mf",
        _3mf(),
        purpose="source",
    )
    assert source.status_code == 201, source.text
    source_id = source.json()["files"][-1]["id"]
    published = content_client.post(
        "/api/models/me/delete-source/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert published.status_code == 200, published.text
    assert len(_storage_files()) == 2

    deleted = content_client.delete(
        f"/api/models/me/delete-source/files/{source_id}",
        headers=content_headers(account["csrf_token"]),
    )
    assert deleted.status_code == 204
    assert len(_storage_files()) == 1
    owner = content_client.get("/api/models/me/delete-source")
    assert owner.status_code == 200
    assert len(owner.json()["files"]) == 1
    public = content_client.get("/api/models/delete-source")
    assert public.status_code == 200
    assert len(public.json()["files"]) == 1
    public_file = public.json()["files"][0]
    assert public_file["filename"] == "model.stl"
    download = content_client.get(
        f"/api/models/delete-source/files/{public_file['id']}/download"
    )
    assert download.status_code == 200
    assert download.content == _stl_ascii()


def test_publish_rejects_invalid_primary_format(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="legacy-format",
        display_name="Legacy Format",
    )
    _create_model(content_client, account, title="Legacy Format", slug="legacy-format")
    uploaded = _upload(
        content_client, account, "legacy-format", "part.stl", _stl_ascii()
    )
    assert uploaded.status_code == 201, uploaded.text

    model = _model_by_slug("legacy-format")
    with SessionLocal() as db:
        db.execute(
            update(ModelFile)
            .where(
                ModelFile.model_id == model.id,
                ModelFile.is_current.is_(True),
            )
            .values(format="obj")
        )
        db.commit()

    response = content_client.post(
        "/api/models/me/legacy-format/publish",
        json={"visibility": "public"},
        headers=content_headers(account["csrf_token"]),
    )
    assert response.status_code == 409
    assert "stl, 3mf or glb" in response.json()["detail"].lower()
    assert content_client.get("/api/models/legacy-format").status_code == 404
    files = _files("legacy-format")
    assert len(files) == 1
    assert files[0].is_current is True
    assert files[0].format == "obj"


def test_3mf_path_traversal_is_rejected(
    content_client, content_fake_email
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="3mf-traversal",
        display_name="3MF Traversal",
    )
    _create_model(
        content_client, account, title="3MF Traversal", slug="3mf-traversal"
    )
    traversal = _append_zip_entry(_3mf(), "../evil.txt", b"escaped")
    response = _upload(
        content_client,
        account,
        "3mf-traversal",
        "evil.3mf",
        traversal,
    )
    assert response.status_code == 422
    assert "path" in response.json()["detail"].lower() or "unsafe" in response.json()[
        "detail"
    ].lower()
    assert _storage_files() == []


def test_3mf_uncompressed_and_model_xml_limits_are_enforced(
    content_client, content_fake_email, monkeypatch
):
    from app.services import asset_validation

    account = _maker(
        content_client,
        content_fake_email,
        slug="3mf-limits",
        display_name="3MF Limits",
    )
    _create_model(content_client, account, title="3MF Limits", slug="3mf-limits")

    bomb = _append_zip_entry(_3mf(), "big.bin", b"x" * 5000)
    monkeypatch.setattr(asset_validation, "MAX_3MF_UNCOMPRESSED_BYTES", 1000)
    response = _upload(content_client, account, "3mf-limits", "bomb.3mf", bomb)
    assert response.status_code == 422
    assert "size" in response.json()["detail"].lower()

    monkeypatch.setattr(asset_validation, "MAX_3MF_MODEL_XML_BYTES", 100)
    response = _upload(content_client, account, "3mf-limits", "xml.3mf", _3mf())
    assert response.status_code == 422
    assert "model xml" in response.json()["detail"].lower()
    assert _storage_files() == []


def test_concurrent_uploads_never_exceed_account_quota(
    content_client, content_fake_email, monkeypatch
):
    from app.core.config import settings

    account = _maker(
        content_client,
        content_fake_email,
        slug="race-quota",
        display_name="Race Quota",
    )
    _create_model(content_client, account, title="Race Quota", slug="race-quota")
    first = _upload(content_client, account, "race-quota", "first.stl", _stl_ascii())
    assert first.status_code == 201, first.text

    monkeypatch.setattr(
        settings, "asset_max_account_bytes", len(_stl_ascii()) * 2 + 1
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda name: _upload(
                    content_client, account, "race-quota", name, _stl_ascii()
                ),
                ["race-a.stl", "race-b.stl"],
            )
        )

    assert sorted(result.status_code for result in results) == [201, 403]
    files = _files("race-quota")
    assert len(files) == 2
    assert sum(
        1 for file in files if file.purpose == "primary" and file.is_current
    ) == 1
    assert len(_storage_files()) == 2


def test_primary_swap_failure_keeps_old_current_and_removes_new_blob(
    content_client, content_fake_email, monkeypatch
):
    account = _maker(
        content_client,
        content_fake_email,
        slug="swap-failure",
        display_name="Swap Failure",
    )
    _create_model(content_client, account, title="Swap Failure", slug="swap-failure")
    first = _upload(
        content_client, account, "swap-failure", "first.stl", _stl_ascii()
    )
    assert first.status_code == 201, first.text
    first_id = first.json()["files"][0]["id"]
    assert len(_storage_files()) == 1

    def fail_commit(self):
        raise RuntimeError("simulated commit failure")

    monkeypatch.setattr(Session, "commit", fail_commit)
    with pytest.raises(RuntimeError, match="simulated commit failure"):
        _upload(content_client, account, "swap-failure", "second.stl", _stl_ascii())

    monkeypatch.undo()
    assert len(_storage_files()) == 1
    files = _files("swap-failure")
    assert len(files) == 1
    assert files[0].id == first_id
    assert files[0].is_current is True
    download = content_client.get(
        f"/api/models/me/swap-failure/files/{first_id}/download"
    )
    assert download.status_code == 200
    assert download.content == _stl_ascii()


def test_erasure_retries_private_blob_cleanup(content_client, content_fake_email, monkeypatch):
    from app.db.models import PendingPurge
    from app.services.erasure import purge
    from app.services.storage import get_asset_storage

    c = content_client
    user = _maker(c, content_fake_email, slug="private-maker", display_name="Private")
    _create_model(c, user, slug="private-frame", title="Private frame")
    _upload(c, user, "private-frame", "test.stl", _stl_ascii()).raise_for_status()
    with SessionLocal() as db:
        key = db.scalar(select(ModelFile.storage_key).join(Model).where(Model.slug == "private-frame"))
    storage = get_asset_storage()
    assert storage.exists(key)

    def offline(*args, **kwargs):
        raise OSError("offline")

    with monkeypatch.context() as patch:
        patch.setattr(type(storage), "delete", offline)
        assert c.post("/api/privacy/remove", headers=content_headers(user["csrf_token"]),
                      json={"password": user["password"], "confirmation": "DELETE"}).status_code == 204
    with SessionLocal() as db:
        assert not db.scalar(select(Model.id).filter_by(slug="private-frame"))
        assert db.get(PendingPurge, key)
        purge(db, [key])
        assert not db.get(PendingPurge, key)
    assert not storage.exists(key)
