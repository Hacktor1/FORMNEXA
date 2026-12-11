"""Backend tests for project asset upload, validation, delivery and cleanup."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sqlite3
import struct
import zipfile
from pathlib import Path

import pytest
from sqlalchemy import inspect

from app.core.config import settings
from app.db.models import ProjectAsset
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


def _glb() -> bytes:
    payload = json.dumps(
        {"asset": {"version": "2"}, "scenes": [{"nodes": []}], "nodes": []}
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

    unpublish = content_client.post(
        "/api/projects/me/asset-private/unpublish",
        headers={"X-CSRF-Token": account["csrf_token"]},
    )
    assert unpublish.status_code == 200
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
        assert version == "0007_model_ownership_lifecycle"
    finally:
        connection.close()