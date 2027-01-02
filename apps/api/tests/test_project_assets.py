"""Backend tests for project asset upload, validation, delivery and cleanup."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import json
import os
import sqlite3
import struct
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.core.body_limit import BodyLimitMiddleware
from app.core.config import settings
from app.db.models import ProjectAsset, ModelFile
from app.db.session import SessionLocal
from content_helpers import (
    ContentFakeEmailSender,
    create_creator_via_api,
    create_project_via_api,
    create_verified_content,
    login_as,
)


def _stl_ascii() -> bytes:
    return (
        b"solid smoke\n"
        b"facet normal 0 0 1\n"
        b"outer loop\n"
        b"vertex 0 0 0\n"
        b"vertex 1 0 0\n"
        b"vertex 0 1 0\n"
        b"endloop\n"
        b"endfacet\n"
        b"endsolid smoke\n"
    )


def _stl_binary() -> bytes:
    header = b"solid binary-smoke".ljust(80, b"\0")
    triangle = struct.pack(
        "<12fH",
        0.0,
        0.0,
        1.0,
        1.0,
        0.0,
        0.0,
        0.0,
        1.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0,
    )
    return header + struct.pack("<I", 1) + triangle


def _chunk(chunk_type: bytes, data: bytes, padding: bytes = b"\0") -> bytes:
    padded = data + padding * ((-len(data)) % 4)
    return struct.pack("<I4s", len(padded), chunk_type) + padded


def _glb(version: str = "2") -> bytes:
    payload = json.dumps(
        {"asset": {"version": version}, "scenes": [{"nodes": []}], "nodes": []}
    ).encode()
    json_chunk = _chunk(b"JSON", payload, b" ")
    bin_chunk = _chunk(b"BIN\0", b"\0" * 8)
    length = 12 + len(json_chunk) + len(bin_chunk)
    return b"glTF" + struct.pack("<II", 2, length) + json_chunk + bin_chunk


def _three_mf() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><Types '
            'xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="model" '
            'ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
            "</Types>",
        )
        archive.writestr(
            "_rels/.rels",
            '<?xml version="1.0"?><Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            "</Relationships>",
        )
        archive.writestr(
            "3D/3dmodel.model",
            '<?xml version="1.0"?><model unit="millimeter" '
            'xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            "<resources></resources><build></build></model>",
        )
    return buffer.getvalue()


def _png() -> bytes:
    import zlib

    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + chunk_type
            + data
            + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def _jpeg() -> bytes:
    return base64.b64decode(
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgICAgMCAgIDAwMDBAYEBAQEBAgGBgUGCQgK"
        "CgkICQkKDA8MCgsOCwkJDRENDg8QEBEQCgwSExIQEw8QEBD/2wBDAQMDAwQDBAgEBAgQCwk"
        "LEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBD/"
        "wAARCAACAAIDAREAAhEBAxEB/8QAFAABAAAAAAAAAAAAAAAAAAAACP/EABQQAQAAAAAAAAAA"
        "AAAAAAAAAA/EABQRAQAAAAAAAAAAAAAAAAAAAAD/2gAMAwEAAhEDEQA/ADoDFU3/2Q=="
    )


def _webp() -> bytes:
    payload = b"VP8X" + struct.pack("<I", 10) + b"\0" * 10
    body = b"WEBP" + payload
    return b"RIFF" + struct.pack("<I", len(body)) + body


_VALID_FILES = {
    "model.stl": _stl_ascii(),
    "binary.stl": _stl_binary(),
    "model.3mf": _three_mf(),
    "model.glb": _glb(),
    "image.png": _png(),
    "image.jpg": _jpeg(),
    "image.webp": _webp(),
}


def _storage_root() -> Path:
    return Path(os.environ["FORMNEXA_ASSET_STORAGE_ROOT"])


def _storage_files() -> list[Path]:
    return [path for path in _storage_root().rglob("*") if path.is_file()]


def _upload(
    client,
    account: dict,
    slug: str,
    filename: str,
    data: bytes,
    *,
    content_type: str = "application/octet-stream",
    display_name: str | None = None,
    description: str | None = None,
    sort_order: int | None = None,
    headers: dict[str, str] | None = None,
):
    form = {}
    if display_name is not None:
        form["display_name"] = display_name
    if description is not None:
        form["description"] = description
    if sort_order is not None:
        form["sort_order"] = str(sort_order)
    return client.post(
        f"/api/projects/me/{slug}/assets",
        data=form or None,
        files={"file": (filename, data, content_type)},
        headers=headers if headers is not None else {"X-CSRF-Token": account["csrf_token"]},
    )


def _account_project(
    client,
    sender: ContentFakeEmailSender,
    *,
    slug: str,
    title: str,
    visibility: str = "private",
    status: str = "draft",
):
    account = create_verified_content(client, sender, name=title.title())
    assert (
        create_creator_via_api(
            client,
            account["csrf_token"],
            display_name=title.title(),
            slug=f"{slug}-creator",
        ).status_code
        == 201
    )
    response = create_project_via_api(
        client,
        account["csrf_token"],
        title=title,
        slug=slug,
        summary=f"Summary for {slug}",
        description=f"Description for {slug}",
    )
    assert response.status_code == 201, response.text
    project = response.json()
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


def _create_model(client, account: dict, *, slug: str, title: str) -> dict:
    response = client.post(
        "/api/models/me",
        json={"title": title, "slug": slug, "description": f"Model {slug}."},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _upload_model(
    client,
    account: dict,
    slug: str,
    filename: str,
    data: bytes,
):
    return client.post(
        f"/api/models/me/{slug}/files?purpose=primary",
        files={"file": (filename, data, "model/stl")},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )


def test_valid_formats_are_accepted_with_correct_checksum_and_download(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-formats",
        title="Asset Formats",
    )
    for filename, data in _VALID_FILES.items():
        response = _upload(content_client, account, "asset-formats", filename, data)
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["filename"] == filename
        assert body["sha256"] == hashlib.sha256(data).hexdigest()
        assert body["size_bytes"] == len(data)
        assert body["asset_type"] in {"3d_model", "image"}
        assert body["format"] in {"stl", "3mf", "glb", "jpg", "png", "webp"}
        assert body["is_public"] is False
        assert body["download_url"].startswith("/api/projects/me/asset-formats/assets/")
        assert "/storage/" not in response.text
        assert "storage_key" not in body
        download = content_client.get(
            body["download_url"],
            headers={"X-CSRF-Token": account["csrf_token"]},
        )
        assert download.status_code == 200
        assert download.content == data
        assert download.headers["content-type"] == body["mime_type"]

    # Duplicate filenames are allowed; storage keys remain unique.
    first = _upload(content_client, account, "asset-formats", "duplicate.stl", _stl_ascii())
    second = _upload(content_client, account, "asset-formats", "duplicate.stl", _stl_ascii())
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    listed = content_client.get(
        "/api/projects/me/asset-formats/assets",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert listed.status_code == 200
    assert len(listed.json()["assets"]) == len(_VALID_FILES) + 2


def test_rejects_extensions_and_svg_executables(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-invalid-ext",
        title="Asset Invalid Extensions",
    )
    for filename, data in [
        ("notes.txt", b"not an asset"),
        ("image.svg", b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"),
        ("program.exe", b"MZ\x90\x00"),
        ("model.stl.gz", _stl_ascii()),
    ]:
        response = _upload(content_client, account, "asset-invalid-ext", filename, data)
        assert response.status_code == 422, response.text
        assert "Unsupported" in response.json()["detail"]


def test_rejects_content_that_does_not_match_extension(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-mismatch",
        title="Asset Mismatch",
    )
    cases = [
        ("fake.png", _stl_ascii()),
        ("fake.stl", _png()),
        ("fake.glb", b"glTF" + b"\0" * 12),
        ("fake.3mf", b"not a zip"),
        ("fake.jpg", _png()),
        ("fake.webp", _png()),
    ]
    for filename, data in cases:
        response = _upload(content_client, account, "asset-mismatch", filename, data)
        assert response.status_code == 422, response.text
        assert response.json()["detail"] != ""
    assert _storage_files() == []


def test_does_not_trust_declared_mime_type(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-mime",
        title="Asset MIME",
    )
    # A valid STL with a text/plain declaration is accepted: the extension
    # and content decide, not the client's Content-Type.
    response = _upload(
        content_client,
        account,
        "asset-mime",
        "valid.stl",
        _stl_ascii(),
        content_type="text/plain",
    )
    assert response.status_code == 201, response.text

    # A PNG named .stl is rejected even when the client claims model/stl.
    mismatch = _upload(
        content_client,
        account,
        "asset-mime",
        "wrong.stl",
        _png(),
        content_type="model/stl",
    )
    assert mismatch.status_code == 422
    assert "content" in mismatch.json()["detail"].lower() or "extension" in mismatch.json()[
        "detail"
    ].lower()


def test_rejects_empty_and_oversized_files(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-limits",
        title="Asset Limits",
    )
    empty = _upload(content_client, account, "asset-limits", "empty.stl", b"")
    assert empty.status_code == 422
    assert "empty" in empty.json()["detail"].lower()

    monkeypatch.setattr(settings, "asset_max_file_bytes", 1024)
    too_large = _upload(
        content_client,
        account,
        "asset-limits",
        "large.stl",
        _stl_ascii() + b"\n" * 2048,
    )
    assert too_large.status_code == 413
    assert "maximum size" in too_large.json()["detail"].lower()
    assert _storage_files() == []


def test_requires_authentication_and_csrf(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-auth",
        title="Asset Auth",
    )
    assert (
        content_client.post(
            "/api/projects/me/asset-auth/assets",
            files={"file": ("x.stl", _stl_ascii(), "model/stl")},
        ).status_code
        in {401, 403}
    )
    assert (
        content_client.post(
            "/api/projects/me/asset-auth/assets",
            files={"file": ("x.stl", _stl_ascii(), "model/stl")},
        ).status_code
        in {401, 403}
    )
    wrong_csrf = _upload(
        content_client,
        account,
        "asset-auth",
        "x.stl",
        _stl_ascii(),
        headers={"X-CSRF-Token": "wrong-token"},
    )
    assert wrong_csrf.status_code == 403
    uploaded = _upload(content_client, account, "asset-auth", "x.stl", _stl_ascii())
    assert uploaded.status_code == 201
    listed = content_client.get(
        "/api/projects/me/asset-auth/assets",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert listed.status_code == 200
    asset_id = listed.json()["assets"][0]["id"]
    assert (
        content_client.patch(
            f"/api/projects/me/asset-auth/assets/{asset_id}",
            json={"display_name": "Nope"},
        ).status_code
        == 403
    )
    assert (
        content_client.delete(
            f"/api/projects/me/asset-auth/assets/{asset_id}"
        ).status_code
        == 403
    )


def test_cross_account_access_is_forbidden(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    owner, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-owner",
        title="Asset Owner",
    )
    uploaded = _upload(
        content_client,
        owner,
        "asset-owner",
        "owned.stl",
        _stl_ascii(),
        display_name="Owned",
    )
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]

    other_account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-other",
        title="Asset Other",
    )
    login_as(content_client, other_account)
    csrf = other_account["csrf_token"]
    assert (
        content_client.get(
            "/api/projects/me/asset-owner/assets",
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 404
    )
    assert (
        content_client.post(
            "/api/projects/me/asset-owner/assets",
            files={"file": ("steal.stl", _stl_ascii(), "model/stl")},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 404
    )
    assert (
        content_client.patch(
            f"/api/projects/me/asset-owner/assets/{asset_id}",
            json={"display_name": "Stolen"},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 404
    )
    assert (
        content_client.delete(
            f"/api/projects/me/asset-owner/assets/{asset_id}",
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 404
    )
    assert (
        content_client.get(
            f"/api/projects/me/asset-owner/assets/{asset_id}/download",
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 404
    )
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 404


def test_private_and_draft_assets_are_never_public(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-private",
        title="Asset Private",
    )
    uploaded = _upload(content_client, account, "asset-private", "private.stl", _stl_ascii())
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]

    assert content_client.get("/api/projects/asset-private/assets").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}/download").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}/preview").status_code == 404

    # Publishing a private project does not make it public: visibility is
    # a separate, current property.
    private_publish = content_client.post(
        "/api/projects/me/asset-private/publish",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert private_publish.status_code == 200
    assert content_client.get("/api/projects/asset-private/assets").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 404

    public = content_client.patch(
        "/api/projects/me/asset-private",
        json={"visibility": "public"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert public.status_code == 200
    assert content_client.get("/api/projects/asset-private/assets").status_code == 200
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 200
    assert content_client.get(f"/api/assets/{asset_id}/download").status_code == 200

    sensitive_urls = [
        "/api/projects/asset-private", "/api/projects/asset-private/assets",
        f"/api/assets/{asset_id}", f"/api/assets/{asset_id}/download",
    ]
    for url in sensitive_urls:
        visible = content_client.get(url)
        assert visible.status_code == 200
        assert "no-store" in visible.headers["cache-control"]
    metadata = content_client.get(f"/api/assets/{asset_id}").json()
    assert metadata["sha256"] == hashlib.sha256(_stl_ascii()).hexdigest()
    assert "storage_key" not in metadata

    unpublish = content_client.post(
        "/api/projects/me/asset-private/unpublish",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert unpublish.status_code == 200
    for url in sensitive_urls:
        hidden = content_client.get(url)
        assert hidden.status_code == 404
        assert "no-store" in hidden.headers["cache-control"]
    assert content_client.get("/api/projects/asset-private/assets").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}/download").status_code == 404

    # A published project can be made private immediately.
    republished = content_client.post(
        "/api/projects/me/asset-private/publish",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert republished.status_code == 200
    private = content_client.patch(
        "/api/projects/me/asset-private",
        json={"visibility": "private"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert private.status_code == 200
    assert content_client.get("/api/projects/asset-private/assets").status_code == 404
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 404

    # Restoring public visibility restores access for the published project.
    restored = content_client.patch(
        "/api/projects/me/asset-private",
        json={"visibility": "public"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert restored.status_code == 200
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 200


def test_unlisted_is_directly_reachable_but_not_in_discovery(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    owner, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-unlisted",
        title="Asset Unlisted",
        visibility="unlisted",
        status="published",
    )
    uploaded = _upload(content_client, owner, "asset-unlisted", "unlisted.stl", _stl_ascii())
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]

    # Direct project URL and asset URL work...
    assert content_client.get("/api/projects/asset-unlisted/assets").status_code == 200
    assert content_client.get(f"/api/assets/{asset_id}").status_code == 200
    assert content_client.get(f"/api/assets/{asset_id}/download").status_code == 200

    # ...but the unlisted project is absent from public discovery.
    other, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-public-other",
        title="Asset Public Other",
        visibility="public",
        status="published",
    )
    listing = content_client.get("/api/projects?limit=100")
    assert listing.status_code == 200
    slugs = [project["slug"] for project in listing.json()["projects"]]
    assert "asset-unlisted" not in slugs
    assert "asset-public-other" in slugs


def test_public_preview_supports_glb_and_not_stl(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-preview",
        title="Asset Preview",
        visibility="public",
        status="published",
    )
    glb = _upload(content_client, account, "asset-preview", "model.glb", _glb())
    assert glb.status_code == 201
    glb_id = glb.json()["id"]
    stl = _upload(content_client, account, "asset-preview", "model.stl", _stl_ascii())
    assert stl.status_code == 201
    stl_id = stl.json()["id"]

    preview = content_client.get(f"/api/assets/{glb_id}/preview")
    assert preview.status_code == 200
    assert preview.content == _glb()
    assert preview.headers["content-type"] == "model/gltf-binary"

    stl_preview = content_client.get(f"/api/assets/{stl_id}/preview")
    assert stl_preview.status_code == 404


def test_deleting_asset_or_project_cleans_storage(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-cleanup",
        title="Asset Cleanup",
    )
    uploaded = _upload(content_client, account, "asset-cleanup", "cleanup.stl", _stl_ascii())
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]
    assert len(_storage_files()) == 1

    assert (
        content_client.delete(
            f"/api/projects/me/asset-cleanup/assets/{asset_id}",
            headers={"X-CSRF-Token": account["csrf_token"]},
        ).status_code
        == 204
    )
    assert _storage_files() == []
    assert (
        content_client.get(
            f"/api/projects/me/asset-cleanup/assets/{asset_id}",
            headers={"X-CSRF-Token": account["csrf_token"]},
        ).status_code
        == 404
    )

    second = _upload(content_client, account, "asset-cleanup", "cleanup2.stl", _stl_ascii())
    assert second.status_code == 201
    assert len(_storage_files()) == 1
    assert (
        content_client.delete(
            "/api/projects/me/asset-cleanup",
            headers={"X-CSRF-Token": account["csrf_token"]},
        ).status_code
        == 204
    )
    assert _storage_files() == []
    assert content_client.get("/api/projects/asset-cleanup").status_code == 404


def test_account_quota_is_enforced(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-quota",
        title="Asset Quota",
    )
    first = _upload(content_client, account, "asset-quota", "first.stl", _stl_ascii())
    assert first.status_code == 201
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(_stl_ascii()) + 5)
    second = _upload(content_client, account, "asset-quota", "second.stl", _stl_ascii())
    assert second.status_code == 409
    assert "quota" in second.json()["detail"].lower()
    assert len(_storage_files()) == 1


def test_concurrent_asset_uploads_never_exceed_account_quota(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-race",
        title="Asset Race",
    )
    payload = _stl_ascii()
    # Each upload alone fits, but the two together do not.  The per-user lock
    # must serialize them and re-check the quota inside the transaction.
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(payload) + 1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda name: _upload(content_client, account, "asset-race", name, payload),
                ["race-a.stl", "race-b.stl"],
            )
        )

    assert sorted(result.status_code for result in results) == [201, 409]
    listed = content_client.get(
        "/api/projects/me/asset-race/assets",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert listed.status_code == 200
    assert len(listed.json()["assets"]) == 1
    # The rejected upload must not leave a second database row or blob.
    assert len(_storage_files()) == 1


def test_concurrent_asset_and_model_uploads_never_exceed_account_quota(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, project = _account_project(
        content_client,
        content_fake_email,
        slug="cross-type-quota",
        title="Cross Type Quota",
    )
    model = _create_model(
        content_client,
        account,
        slug="cross-type-model",
        title="Cross Type Model",
    )

    payload = _stl_ascii()
    # Each upload alone fits; the account quota is one byte shorter than
    # their combined size.  The project-asset and model-file paths must share
    # the same per-user lock and quota re-check.
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(payload) * 2 - 1)

    def upload_asset():
        return _upload(
            content_client,
            account,
            project["slug"],
            "cross-asset.stl",
            payload,
        )

    def upload_model():
        return _upload_model(
            content_client,
            account,
            "cross-type-model",
            "cross-model.stl",
            payload,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda fn: fn(), [upload_asset, upload_model]))

    assert sum(result.status_code == 201 for result in results) == 1
    assert all(result.status_code in {201, 403, 409} for result in results)

    with SessionLocal() as db:
        asset_count = db.scalar(
            select(func.count())
            .select_from(ProjectAsset)
            .where(ProjectAsset.project_id == project["id"])
        )
        model_count = db.scalar(
            select(func.count())
            .select_from(ModelFile)
            .where(ModelFile.model_id == model["id"])
        )
    assert asset_count + model_count == 1
    assert len(_storage_files()) == 1


def _run_body_limit_middleware(
    chunks: list[bytes],
    *,
    content_length: str | None = None,
    extra_content_length: str | None = None,
    path: str = "/api/projects/me/project/assets",
):
    """Exercise BodyLimitMiddleware directly with a minimal ASGI app."""
    sent: list[dict] = []
    messages = [
        {
            "type": "http.request",
            "body": chunk,
            "more_body": index < len(chunks) - 1,
        }
        for index, chunk in enumerate(chunks)
    ]

    headers: list[tuple[bytes, bytes]] = []
    if content_length is not None:
        headers.append((b"content-length", content_length.encode("ascii")))
    if extra_content_length is not None:
        headers.append((b"content-length", extra_content_length.encode("ascii")))

    async def receive():
        if messages:
            return messages.pop(0)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        body = b""
        while True:
            message = await receive()
            if message["type"] != "http.request":
                break
            body += message.get("body", b"")
            if not message.get("more_body"):
                break
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": body})

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
    }
    asyncio.run(BodyLimitMiddleware(app)(scope, receive, send))
    return sent


def test_body_limit_middleware_handles_chunked_and_misleading_content_length(
    monkeypatch,
):
    monkeypatch.setattr(settings, "asset_request_max_bytes", 1024)
    oversized = [b"a" * 600, b"b" * 600]

    # Chunked request with no Content-Length must still be capped.
    sent = _run_body_limit_middleware(oversized)
    assert sent[0]["status"] == 413

    # An over-large declared Content-Length is rejected before reading.
    sent = _run_body_limit_middleware(oversized, content_length="2048")
    assert sent[0]["status"] == 413

    # A lying Content-Length smaller than the actual body cannot bypass the cap.
    sent = _run_body_limit_middleware(oversized, content_length="100")
    assert sent[0]["status"] == 413

    # Invalid or conflicting Content-Length is a client error.
    sent = _run_body_limit_middleware(oversized, content_length="not-a-number")
    assert sent[0]["status"] == 400
    sent = _run_body_limit_middleware(
        oversized, content_length="100", extra_content_length="200"
    )
    assert sent[0]["status"] == 400

    # Under the cap, a chunked body is passed through unchanged.
    sent = _run_body_limit_middleware([b"a" * 600, b"b" * 400])
    assert sent[0]["status"] == 200
    assert b"".join(
        message.get("body", b"") for message in sent if message["type"] == "http.response.body"
    ) == b"a" * 600 + b"b" * 400


def test_asset_upload_over_request_body_limit_returns_413(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-body-limit",
        title="Asset Body Limit",
    )
    monkeypatch.setattr(settings, "asset_request_max_bytes", 1024)
    response = _upload(
        content_client,
        account,
        "asset-body-limit",
        "large.stl",
        _stl_ascii() + b"\n" * 2048,
    )
    assert response.status_code == 413
    assert "maximum size" in response.json()["detail"].lower()
    assert _storage_files() == []


def test_small_upload_under_request_body_limit_succeeds(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-body-limit-small",
        title="Asset Body Limit Small",
    )
    monkeypatch.setattr(settings, "asset_request_max_bytes", 1024)
    response = _upload(
        content_client,
        account,
        "asset-body-limit-small",
        "small.stl",
        _stl_ascii(),
    )
    assert response.status_code == 201, response.text
    assert len(_storage_files()) == 1


def _multipart_body(filename: str, data: bytes, boundary: str) -> bytes:
    return (
        f"--{boundary}\r\n".encode()
        + f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
        + b"Content-Type: model/stl\r\n\r\n"
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )


async def _post_chunked_asgi(
    app,
    *,
    path: str,
    body: bytes,
    boundary: str,
    cookie: str,
    csrf_token: str,
    content_length: str | None = None,
) -> tuple[int, bytes]:
    """Call the real ASGI app with a chunked body and optional Content-Length."""
    messages = []
    for index in range(0, len(body), 512):
        messages.append(
            {
                "type": "http.request",
                "body": body[index : index + 512],
                "more_body": index + 512 < len(body),
            }
        )

    async def receive():
        return messages.pop(0) if messages else {"type": "http.disconnect"}

    state: dict[str, object] = {}

    async def send(message):
        if message["type"] == "http.response.start":
            state["status"] = message["status"]
        elif message["type"] == "http.response.body":
            state.setdefault("body", b"")
            state["body"] = state["body"] + message.get("body", b"")

    headers = [
        (b"host", b"testserver"),
        (b"cookie", f"formnexa_session={cookie}".encode()),
        (b"x-csrf-token", csrf_token.encode()),
        (b"content-type", f"multipart/form-data; boundary={boundary}".encode()),
    ]
    if content_length is not None:
        headers.append((b"content-length", content_length.encode("ascii")))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
    }
    await app(scope, receive, send)
    return int(state["status"]), state.get("body", b"")


def test_asset_upload_chunked_without_content_length_is_limited(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, project = _account_project(
        content_client,
        content_fake_email,
        slug="asset-chunked-limit",
        title="Asset Chunked Limit",
    )
    project_slug = project["slug"]
    monkeypatch.setattr(settings, "asset_request_max_bytes", 1024)
    boundary = "formnexaChunk"
    body = _multipart_body(
        "large.stl",
        _stl_ascii() + b"\n" * 2048,
        boundary,
    )

    status, response_body = asyncio.run(
        _post_chunked_asgi(
            content_client.app,
            path=f"/api/projects/me/{project_slug}/assets",
            body=body,
            boundary=boundary,
            cookie=content_client.cookies.get("formnexa_session") or "",
            csrf_token=account["csrf_token"],
        )
    )
    assert status == 413
    assert b"exceeds the maximum size" in response_body
    assert _storage_files() == []

    # A lying Content-Length must not let the same oversized body through.
    status, response_body = asyncio.run(
        _post_chunked_asgi(
            content_client.app,
            path=f"/api/projects/me/{project_slug}/assets",
            body=body,
            boundary=boundary,
            cookie=content_client.cookies.get("formnexa_session") or "",
            csrf_token=account["csrf_token"],
            content_length="100",
        )
    )
    assert status == 413
    assert b"exceeds the maximum size" in response_body
    assert _storage_files() == []


def test_asset_upload_commit_failure_rolls_back_and_removes_blob(
    content_client,
    content_fake_email: ContentFakeEmailSender,
    monkeypatch,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-rollback",
        title="Asset Rollback",
    )

    original_commit = Session.commit

    def fail_commit(self):
        frame = sys._getframe()
        while frame:
            if frame.f_code.co_name == "create_asset":
                raise HTTPException(status_code=500, detail="simulated commit failure")
            frame = frame.f_back
        return original_commit(self)

    monkeypatch.setattr(Session, "commit", fail_commit)
    response = _upload(content_client, account, "asset-rollback", "rollback.stl", _stl_ascii())
    assert response.status_code == 500
    assert _storage_files() == []
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ProjectAsset)) == 0


def test_metadata_update_and_ordering(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-update",
        title="Asset Update",
    )
    uploaded = _upload(
        content_client,
        account,
        "asset-update",
        "update.stl",
        _stl_ascii(),
        sort_order=5,
    )
    assert uploaded.status_code == 201
    asset_id = uploaded.json()["id"]

    response = content_client.patch(
        f"/api/projects/me/asset-update/assets/{asset_id}",
        json={
            "display_name": "Renamed model",
            "description": "Updated description",
            "sort_order": 2,
        },
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["display_name"] == "Renamed model"
    assert body["description"] == "Updated description"
    assert body["sort_order"] == 2

    cleared = content_client.patch(
        f"/api/projects/me/asset-update/assets/{asset_id}",
        json={"display_name": None, "description": None},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert cleared.status_code == 200
    assert cleared.json()["display_name"] is None
    assert cleared.json()["description"] is None

    invalid = content_client.patch(
        f"/api/projects/me/asset-update/assets/{asset_id}",
        json={"sort_order": -1},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert invalid.status_code == 422
    extra = content_client.patch(
        f"/api/projects/me/asset-update/assets/{asset_id}",
        json={"storage_key": "evil"},
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert extra.status_code == 422


def test_path_traversal_filenames_and_3mf_entries_are_rejected(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-traversal",
        title="Asset Traversal",
    )
    for filename in ["../../evil.png", "..\\evil.png", "/absolute/evil.png", "a/b.png"]:
        response = _upload(content_client, account, "asset-traversal", filename, _png())
        assert response.status_code == 422, response.text

    # A 3MF ZIP containing a traversal entry is rejected even though the
    # archive itself would otherwise be structurally complete.
    traversal_zip = __import__("io").BytesIO()
    with zipfile.ZipFile(traversal_zip, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("_rels/.rels", "<Relationships/>")
        archive.writestr("3D/3dmodel.model", "<model/>")
        archive.writestr("../evil.bin", "evil")
    response = _upload(
        content_client,
        account,
        "asset-traversal",
        "traversal.3mf",
        traversal_zip.getvalue(),
    )
    assert response.status_code == 422


def test_database_contains_metadata_only_not_file_bytes(
    content_client,
    content_fake_email: ContentFakeEmailSender,
):
    account, _ = _account_project(
        content_client,
        content_fake_email,
        slug="asset-db",
        title="Asset DB",
    )
    data = _stl_ascii()
    uploaded = _upload(content_client, account, "asset-db", "db.stl", data)
    assert uploaded.status_code == 201
    columns = {column.name for column in inspect(ProjectAsset).columns}
    assert {"storage_key", "sha256", "size_bytes", "original_filename"} <= columns
    assert not columns & {"data", "content", "payload", "file_data"}
    with SessionLocal() as db:
        row = db.query(ProjectAsset).filter_by(original_filename="db.stl").one()
        assert row.sha256 == hashlib.sha256(data).hexdigest()
        assert row.storage_key != data.decode("ascii", errors="ignore")


def test_project_assets_migration_roundtrip(alembic_runner, tmp_path):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    upgraded = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert upgraded.returncode == 0, upgraded.stderr
    connection = sqlite3.connect(tmp_path / "migration.db")
    try:
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info('project_assets')")
        }
        assert {
            "id",
            "project_id",
            "original_filename",
            "storage_key",
            "asset_type",
            "format",
            "mime_type",
            "size_bytes",
            "sha256",
            "display_name",
            "description",
            "sort_order",
            "created_at",
            "updated_at",
        } <= columns
        indexes = {
            row[1] for row in connection.execute("PRAGMA index_list('project_assets')")
        }
        assert "ix_project_assets_storage_key" in indexes
        assert "ix_project_assets_project_sort" in indexes
    finally:
        connection.close()

    downgraded = alembic_runner("downgrade", "base", database_url=url, cwd="/tmp")
    assert downgraded.returncode == 0, downgraded.stderr
    connection = sqlite3.connect(tmp_path / "migration.db")
    try:
        assert (
            connection.execute(
                "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='project_assets'"
            ).fetchone()[0]
            == 0
        )
    finally:
        connection.close()

    re_upgraded = alembic_runner("upgrade", "head", database_url=url, cwd="/tmp")
    assert re_upgraded.returncode == 0, re_upgraded.stderr
    connection = sqlite3.connect(tmp_path / "migration.db")
    try:
        version = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()[0]
        assert version == "0026_studio"
    finally:
        connection.close()

@pytest.mark.parametrize("version", ["2", "2.0", "1.0", "2.1"])
def test_glb_asset_version_in_memory_and_stream(version: str):
    from app.services.asset_validation import (
        AssetValidationError, validate_asset_stream, validate_model_file,
    )

    data = _glb(version)
    if version in ("2", "2.0"):
        assert validate_model_file("mesh.glb", data).format == "glb"
        assert validate_asset_stream("mesh.glb", io.BytesIO(data)).format == "glb"
    else:
        with pytest.raises(AssetValidationError):
            validate_model_file("mesh.glb", data)
        with pytest.raises(AssetValidationError):
            validate_asset_stream("mesh.glb", io.BytesIO(data))


@pytest.mark.parametrize("limit", ["MAX_3MF_ENTRIES", "MAX_3MF_DIRECTORY_BYTES"])
def test_3mf_directory_bounds_are_shared_by_both_paths(monkeypatch, limit):
    from app.services import asset_validation as validation

    data = _three_mf()
    assert validation.validate_model_file("mesh.3mf", data).format == "3mf"
    monkeypatch.setattr(validation, limit, 1)
    with pytest.raises(validation.AssetValidationError, match="directory"):
        validation.validate_model_file("mesh.3mf", data)
    with pytest.raises(validation.AssetValidationError, match="directory"):
        validation.validate_asset_stream("mesh.3mf", io.BytesIO(data))


def test_3mf_duplicate_names_are_rejected():
    from app.services.asset_validation import AssetValidationError, validate_model_file

    buf = io.BytesIO(_three_mf())
    with zipfile.ZipFile(buf, "a") as archive, pytest.warns(UserWarning):
        archive.writestr("3D/3dmodel.model", "<model/>")
    with pytest.raises(AssetValidationError, match="duplicate"):
        validate_model_file("mesh.3mf", buf.getvalue())


def test_failed_delete_is_private_and_detectable(content_client, content_fake_email, monkeypatch, caplog):
    from app.services.reconcile import inventory
    from app.services.storage import LocalAssetStorage

    account, _ = _account_project(content_client, content_fake_email,
                                  slug="cleanup-error", title="Cleanup Error")
    response = _upload(content_client, account, "cleanup-error", "part.stl", _stl_ascii())
    asset_id = response.json()["id"]

    def denied(*args, **kwargs):
        raise PermissionError("simulated delete failure")

    monkeypatch.setattr(LocalAssetStorage, "delete", denied)
    result = content_client.delete(
        f"/api/projects/me/cleanup-error/assets/{asset_id}",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert result.status_code == 204
    with SessionLocal() as db:
        assert db.get(ProjectAsset, asset_id) is None
    assert content_client.get(f"/api/assets/{asset_id}/download").status_code == 404
    assert "cleanup failed after commit" in caplog.text
    assert inventory(settings.asset_storage_root, [])["orphans"] == 1


def test_release_binary_retention_and_licensed_copy(content_client, content_fake_email, monkeypatch):
    c = content_client
    owner, _ = _account_project(c, content_fake_email, slug="original", title="Retained",
                                visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/original"
    terms = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    assert c.patch(edit, headers=h, json={"license_id": terms["CC BY-SA 4.0"]}).is_success
    data = _stl_ascii()
    asset = _upload(c, owner, "original", "part.stl", data).json()
    path = edit + "/assets/" + str(asset["id"])
    archive = path + "/archive?archived=true"
    assert c.post(archive, headers=h).status_code == 409
    file = c.post(edit + "/publish", headers=h).json()["releases"][0]["files"][0]
    url = file["download_url"]
    assert c.post(archive, headers=h).json()["archived"]
    assert c.get("/api/projects/original/assets").json()["assets"] == []
    assert c.get(f"/api/assets/{asset['id']}/download").status_code == 404
    response = c.get(url)
    assert response.content == data and "no-store" in response.headers["cache-control"]
    assert c.get(url.replace("/0/", "/1/")).status_code == 404
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(data))
    assert _upload(c, owner, "original", "other.stl", data).status_code == 409
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email, name="Other")
    h2 = {"X-CSRF-Token": other["csrf_token"]}
    create_creator_via_api(c, other["csrf_token"], display_name="Other", slug="other-maker").raise_for_status()
    assert c.post(archive, headers=h2).status_code == 404
    fork = c.post("/api/projects/original/releases/1/fork", headers=h2).json()
    dest = "/api/projects/me/" + fork["slug"]
    assert c.post(dest + "/inherit/0").status_code == 403
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(data) - 1)
    assert c.post(dest + "/inherit/0", headers=h2).status_code == 409
    monkeypatch.setattr(settings, "asset_max_account_bytes", len(data))
    copied = c.post(dest + "/inherit/0", headers=h2)
    assert copied.status_code == 201, copied.text
    assert copied.json()["scan_state"] == "clean"
    assert copied.json()["id"] != asset["id"]
    assert c.post(dest + "/inherit/0", headers=h2).status_code == 409
    c.cookies.clear()
    h = {"X-CSRF-Token": login_as(c, owner)["csrf_token"]}
    assert c.post(edit + "/unpublish", headers=h).is_success
    assert c.get(url).status_code == 404
    assert c.post(edit + "/publish", headers=h).is_success
    assert c.delete(path, headers=h).is_success
    assert c.get(url).status_code == 404
    assert c.get("/api/projects/original").json()["releases"][-1]["files"][0]["download_url"] is None
    c.cookies.clear()
    login_as(c, other)
    assert c.get(copied.json()["download_url"]).content == data
    assert c.delete(dest, headers={"X-CSRF-Token": other["csrf_token"]}).is_success


def test_restore_is_a_new_release_and_fails_closed_on_missing_bytes(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_project(c, content_fake_email, slug="restore", title="Before",
                                visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/restore"
    terms = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    c.patch(edit, headers=h, json={"license_id": terms["CC BY 4.0"]}).raise_for_status()
    asset = _upload(c, owner, "restore", "part.stl", _stl_ascii()).json()
    path = edit + "/assets/" + str(asset["id"])
    first = c.post(edit + "/publish", headers=h).json()["releases"][0]
    restore = edit + "/releases/1/restore?expected="
    notice = edit + "/releases/1/notice"
    assert c.post(path + "/archive?archived=true", headers=h).is_success
    assert c.post(restore + "2").status_code == 403
    assert c.post(restore + "1", headers=h).status_code == 409
    assert c.patch(notice, headers=h, json={"note": "Superseded", "deprecated": True}).is_success
    assert c.post(restore + "2", headers=h).status_code == 409
    assert c.post("/api/projects/restore/releases/1/fork", headers=h).status_code == 409
    assert c.patch(notice, headers=h, json={"deprecated": False}).is_success
    assert c.post(restore + "2", headers=h).json() == {"number": 3}
    releases = c.get("/api/projects/restore").json()["releases"]
    assert releases[-1] == first and releases[0]["restored_from"] == 1
    assert c.get(first["files"][0]["download_url"]).content == _stl_ascii()
    assert c.patch(edit, headers=h, json={"license_id": terms["CC BY-SA 4.0"]}).is_success
    assert c.post(restore + "4", headers=h).status_code == 409
    c.patch(edit, headers=h, json={"license_id": terms["CC BY 4.0"]}).raise_for_status()
    assert c.delete(path, headers=h).is_success
    assert c.post(restore + "5", headers=h).status_code == 409
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email)
    foreign = {"X-CSRF-Token": other["csrf_token"]}
    assert c.patch(notice, headers=foreign, json={"deprecated": True}).status_code == 404
    assert c.post(restore + "5", headers=foreign).status_code == 404


def test_account_zip_scope_and_integrity(content_client, content_fake_email):
    import io
    import json
    import zipfile
    from app.services.storage import get_asset_storage

    c = content_client
    owner, _ = _account_project(c, content_fake_email, slug="personal", title="Personal")
    data = _stl_ascii()
    asset = _upload(c, owner, "personal", "piece.stl", data).json()
    auth = {"password": owner["password"]}
    h = {"X-CSRF-Token": owner["csrf_token"]}
    url = "/api/privacy/archive"
    assert c.post(url, json=auth).status_code == 403
    package = c.post(url, headers=h, json=auth)
    assert "no-store" in package.headers["cache-control"]
    with zipfile.ZipFile(io.BytesIO(package.content)) as z:
        entry, = json.loads(z.read("account.json"))["files"]
        assert z.read(entry["path"]) == data
        assert "storage_key" not in entry and entry["filename"] == "piece.stl"
    with SessionLocal.begin() as db:
        row = db.get(ProjectAsset, asset["id"])
        key = row.storage_key
        row.sha256 = "0" * 64
    with zipfile.ZipFile(io.BytesIO(c.post(url, headers=h, json=auth).content)) as z:
        assert z.namelist() == ["account.json"]
        assert json.loads(z.read("account.json"))["files"][0]["excluded"] == "integrity"
    assert get_asset_storage().exists(key)
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email, name="Other")
    package = c.post(url, headers={"X-CSRF-Token": other["csrf_token"]}, json={"password": other["password"]})
    with zipfile.ZipFile(io.BytesIO(package.content)) as z:
        assert json.loads(z.read("account.json"))["files"] == []


def test_removal_preserves_fork_and_revokes_historical_files(content_client, content_fake_email):
    from app.db.models import User, AuthAuditEvent, PendingPurge
    from app.services.storage import get_asset_storage
    c = content_client
    owner, _ = _account_project(c, content_fake_email, slug="original", title="Retained",
                                visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    edit = "/api/projects/me/original"
    terms = {x["name"]: x["id"] for x in c.get("/api/projects/catalog").json()["licenses"]}
    c.patch(edit, headers=h, json={"license_id": terms["CC BY-SA 4.0"]}).raise_for_status()
    asset = _upload(c, owner, "original", "part.stl", _stl_ascii()).json()
    file = c.post(edit + "/publish", headers=h).json()["releases"][0]["files"][0]
    c.post(edit + f"/assets/{asset['id']}/archive?archived=true", headers=h).raise_for_status()
    with SessionLocal() as db:
        key = db.get(ProjectAsset, asset["id"]).storage_key
    c.cookies.clear()
    other = create_verified_content(c, content_fake_email, name="Other")
    h2 = {"X-CSRF-Token": other["csrf_token"]}
    create_creator_via_api(c, other["csrf_token"], display_name="Other", slug="other-maker").raise_for_status()
    fork = c.post("/api/projects/original/releases/1/fork", headers=h2).json()
    c.cookies.clear()
    url = "/api/privacy/remove"
    body = {"password": owner["password"], "confirmation": "DELETE"}
    assert c.post(url, json=body).status_code == 401
    h = {"X-CSRF-Token": login_as(c, owner)["csrf_token"]}
    assert c.post(url, json=body).status_code == 403
    assert c.post(url, headers=h, json=dict(body, confirmation="")).status_code == 422
    assert c.post(url, headers=h, json=dict(body, password="wrong")).status_code == 403
    assert get_asset_storage().exists(key)
    assert c.post(url, headers=h, json=body).status_code == 204
    assert not get_asset_storage().exists(key)
    assert c.get(file["download_url"]).status_code == 404
    assert c.get("/api/workspace").status_code == 401
    with SessionLocal() as db:
        assert db.scalar(select(User).filter_by(email=owner["email"])) is None
        assert db.scalar(select(AuthAuditEvent).filter_by(event_type="account_removed"))
        assert not db.get(PendingPurge, key)
    login_as(c, other)
    surviving = c.get("/api/projects/me/" + fork["slug"]).json()
    assert surviving["lineage"] == fork["lineage"]
    assert surviving["license"] == fork["license"]


def test_inert_electronics_download(content_client, content_fake_email):
    c = content_client
    owner, _ = _account_project(c, content_fake_email, slug="desk-light", title="Light", visibility="public")
    h = {"X-CSRF-Token": owner["csrf_token"]}
    board = b'(kicad_pcb (version 20240108) (generator "fixture") (layers (0 "F.Cu" signal)))'
    firmware = b":0100000000FF\n:00000001FF\n"
    schematic = b'(kicad_sch (version 20231120) (generator "fixture") (lib_symbols))'
    footprint = b'(footprint "Lamp" (version 20240108) (layer "F.Cu"))'
    for name, raw in (("lamp.kicad_mod", schematic), ("lamp.kicad_sch", board),
                      ("lamp.kicad_sch", schematic+b"()"), ("lamp.kicad_mod", footprint[:-1]),
                      ("lamp.hex", board), ("lamp.hex", firmware.replace(b"00FF", b"00FE")),
                      ("lamp.kicad_pcb", board[:-1]), ("lamp.kicad_pcb", board+b"extra")):
        assert _upload(c, owner, "desk-light", name, raw).status_code == 422
    files = []
    for name, raw, kind in (("lamp.hex", firmware, "firmware"), ("lamp.kicad_pcb", board, "pcb"),
                            ("lamp.kicad_mod", footprint, "pcb"), ("lamp.kicad_sch", schematic, "pcb")):
        response = _upload(c, owner, "desk-light", name, raw)
        response.raise_for_status()
        asset = response.json()
        assert asset["asset_type"] == kind and not asset["preview_url"]
        assert c.get(asset["download_url"]).content == raw
        files.append((asset, raw))
    c.post("/api/projects/me/desk-light/publish", headers=h).raise_for_status()
    c.cookies.clear()
    for asset, raw in files:
        path = f"/api/assets/{asset['id']}/download"
        response = c.get(path)
        assert response.content == raw and response.headers["content-type"] == "application/octet-stream"
        assert response.headers["content-disposition"].startswith("attachment")
        assert c.get(asset["download_url"]).status_code == 401
    with SessionLocal.begin() as db:
        db.get(ProjectAsset, asset["id"]).sha256 = "0"*64
    assert c.get(path).status_code == 404
    with SessionLocal.begin() as db:
        db.get(ProjectAsset, asset["id"]).scan_state = "pending"
    assert c.get(path).status_code == 404
    login_as(c, owner)
    assert c.get(asset["download_url"]).status_code == 404
