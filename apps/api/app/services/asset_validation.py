"""Upload validation for FORMNEXA project assets.

The uploaded bytes are never written to PostgreSQL.  This module applies the
extension allowlist and then verifies that the file *content* is a plausible
member of the declared format.  It deliberately does not extract 3MF/ZIP
archives and does not attempt deep malware scanning; see SECURITY.md for the
remaining limitations.
"""

from __future__ import annotations

import io
import json
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

MAX_3MF_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_3MF_MODEL_XML_BYTES = 16 * 1024 * 1024
MAX_STL_TRIPLES = 1_000_000


class AssetValidationError(Exception):
    """A user-submitted file that fails validation (HTTP 422 by default)."""

    status_code = 422

    def __init__(self, detail: str, status_code: int = 422) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class AssetQuotaError(Exception):
    """The authenticated account's storage quota would be exceeded."""

    status_code = 409

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class AssetStorageError(Exception):
    """The storage backend could not persist or read a file."""

    status_code = 500

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True)
class AssetDetection:
    asset_type: str
    format: str
    mime_type: str


_EXTENSIONS: dict[str, tuple[str, str, str]] = {
    ".stl": ("3d_model", "stl", "model/stl"),
    ".3mf": ("3d_model", "3mf", "model/3mf"),
    ".glb": ("3d_model", "glb", "model/gltf-binary"),
    ".jpg": ("image", "jpg", "image/jpeg"),
    ".jpeg": ("image", "jpg", "image/jpeg"),
    ".png": ("image", "png", "image/png"),
    ".webp": ("image", "webp", "image/webp"),
}

# PHASE 1.8B deliberately accepts only real 3D model formats.  Images are
# project assets, not model files; adding them here would let a preview image
# masquerade as a primary model.
_MODEL_EXTENSIONS: dict[str, tuple[str, str, str]] = {
    ".stl": ("3d_model", "stl", "model/stl"),
    ".3mf": ("3d_model", "3mf", "model/3mf"),
    ".glb": ("3d_model", "glb", "model/gltf-binary"),
}


def _fail(detail: str) -> None:
    raise AssetValidationError(detail)


def _ends_with_jpeg_eoi(data: bytes) -> bool:
    return data.rstrip(b"\x00\r\n \t").endswith(b"\xff\xd9")


def _validate_binary_stl(data: bytes) -> bool:
    if len(data) < 84:
        return False
    triangle_count = int.from_bytes(data[80:84], "little")
    if triangle_count <= 0 or triangle_count > MAX_STL_TRIPLES:
        return False
    return len(data) == 84 + triangle_count * 50


def _validate_ascii_stl(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        return False
    lowered = text.lower()
    if not lowered.lstrip().startswith("solid"):
        return False
    if "endsolid" not in lowered:
        return False
    if "facet normal" not in lowered or "vertex" not in lowered:
        return False

    # Parse the structural tokens rather than only counting substrings.  A
    # truncated or synthetic file with the right words must not validate.
    facets = len(re.findall(r"(?m)^\s*facet\b", lowered))
    end_facets = len(re.findall(r"(?m)^\s*endfacet\b", lowered))
    vertices = len(re.findall(r"(?m)^\s*vertex\b", lowered))
    if facets <= 0 or facets != end_facets:
        return False
    if vertices != 3 * facets:
        return False
    return True


def _validate_stl(data: bytes) -> str:
    if _validate_binary_stl(data):
        return "stl"
    if _validate_ascii_stl(data):
        return "stl"
    _fail("STL content is not a valid binary or ASCII STL file.")
    return "stl"  # unreachable, keeps the type checker honest


def _validate_3mf(data: bytes) -> str:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, OSError):
        _fail("3MF is not a valid ZIP/3MF archive.")
        return "3mf"  # unreachable
    with archive:
        required = {"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"}
        names = set(archive.namelist())
        if not required.issubset(names):
            _fail("3MF archive is missing its required package entries.")
            return "3mf"  # unreachable

        total_uncompressed = 0
        for info in archive.infolist():
            name = info.filename
            if name.startswith("/") or "\\" in name:
                _fail("3MF archive contains an unsafe entry path.")
                return "3mf"  # unreachable
            if ".." in PurePosixPath(name).parts:
                _fail("3MF archive contains a path-traversal entry.")
                return "3mf"  # unreachable
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_3MF_UNCOMPRESSED_BYTES:
                _fail("3MF archive expands beyond the supported size limit.")
                return "3mf"  # unreachable

        # Read (and CRC-check) the model document; do not extract it.
        model_info = next(
            info for info in archive.infolist()
            if info.filename == "3D/3dmodel.model"
        )
        if model_info.file_size > MAX_3MF_MODEL_XML_BYTES:
            _fail("3MF model XML exceeds the supported size.")
            return "3mf"  # unreachable
        model_xml = archive.read("3D/3dmodel.model")
    try:
        root = ET.fromstring(model_xml)
    except ET.ParseError:
        _fail("3MF model document is not well-formed XML.")
        return "3mf"  # unreachable
    if root.tag.rsplit("}", 1)[-1] != "model":
        _fail("3MF model document is not a 3D model.")
        return "3mf"  # unreachable
    return "3mf"


def _validate_glb(data: bytes) -> str:
    if len(data) < 20 or data[:4] != b"glTF":
        _fail("GLB content is not a glTF binary asset.")
        return "glb"  # unreachable
    version = int.from_bytes(data[4:8], "little")
    declared_length = int.from_bytes(data[8:12], "little")
    if version != 2 or declared_length != len(data):
        _fail("GLB header is inconsistent with the file length.")
        return "glb"  # unreachable

    offset = 12
    chunks: list[tuple[bytes, bytes]] = []
    while offset < len(data):
        if offset + 8 > len(data):
            _fail("GLB has a truncated chunk header.")
            return "glb"  # unreachable
        chunk_length = int.from_bytes(data[offset : offset + 4], "little")
        chunk_type = data[offset + 4 : offset + 8]
        offset += 8
        if chunk_length > len(data) - offset:
            _fail("GLB chunk length exceeds the file.")
            return "glb"  # unreachable
        chunks.append((chunk_type, data[offset : offset + chunk_length]))
        offset += chunk_length

    if not chunks or chunks[0][0] != b"JSON":
        _fail("GLB is missing its JSON chunk.")
        return "glb"  # unreachable
    if not any(chunk_type == b"BIN\0" for chunk_type, _ in chunks[1:]):
        _fail("GLB is missing its binary chunk.")
        return "glb"  # unreachable
    try:
        document = json.loads(chunks[0][1].rstrip(b"\x00 \t\r\n"))
    except (ValueError, TypeError):
        _fail("GLB JSON chunk is not valid JSON.")
        return "glb"  # unreachable
    if not isinstance(document, dict):
        _fail("GLB JSON chunk is not an object.")
        return "glb"  # unreachable
    asset = document.get("asset")
    if not isinstance(asset, dict) or asset.get("version") != "2":
        _fail("GLB asset version is not 2.")
        return "glb"  # unreachable
    return "glb"


def _validate_png(data: bytes) -> str:
    signature = b"\x89PNG\r\n\x1a\n"
    if len(data) < 33 or data[:8] != signature:
        _fail("PNG content is not a valid PNG image.")
        return "png"  # unreachable
    offset = 8
    saw_ihdr = False
    saw_iend = False
    while offset + 8 <= len(data):
        length = int.from_bytes(data[offset : offset + 4], "big")
        chunk_type = data[offset + 4 : offset + 8]
        if offset + 12 + length > len(data):
            _fail("PNG chunk is truncated.")
            return "png"  # unreachable
        chunk_data = data[offset + 8 : offset + 8 + length]
        stored_crc = int.from_bytes(data[offset + 8 + length : offset + 12 + length], "big")
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            _fail("PNG chunk CRC is invalid.")
            return "png"  # unreachable
        if chunk_type == b"IHDR":
            if length != 13 or saw_ihdr:
                _fail("PNG IHDR chunk is invalid or duplicated.")
                return "png"  # unreachable
            width = int.from_bytes(chunk_data[0:4], "big")
            height = int.from_bytes(chunk_data[4:8], "big")
            bit_depth = chunk_data[8]
            color_type = chunk_data[9]
            if width <= 0 or height <= 0:
                _fail("PNG image dimensions must be positive.")
                return "png"  # unreachable
            if bit_depth not in {1, 2, 4, 8, 16}:
                _fail("PNG bit depth is unsupported.")
                return "png"  # unreachable
            if color_type not in {0, 2, 3, 4, 6}:
                _fail("PNG colour type is unsupported.")
                return "png"  # unreachable
            saw_ihdr = True
        elif chunk_type == b"IEND":
            if length != 0:
                _fail("PNG IEND chunk has a non-zero length.")
                return "png"  # unreachable
            saw_iend = True
            offset += 12 + length
            break
        offset += 12 + length
    if not saw_ihdr or not saw_iend or offset != len(data):
        _fail("PNG image is truncated or has trailing data.")
        return "png"  # unreachable
    return "png"


def _validate_jpeg(data: bytes) -> str:
    if len(data) < 4 or data[:3] != b"\xff\xd8\xff":
        _fail("JPEG content is not a valid JPEG image.")
        return "jpg"  # unreachable
    if not _ends_with_jpeg_eoi(data):
        _fail("JPEG is missing its EOI marker.")
        return "jpg"  # unreachable

    offset = 2
    saw_sof = False
    saw_sos = False
    while offset < len(data):
        if data[offset] != 0xFF:
            # Entropy-coded data or padding; skip one byte.
            offset += 1
            continue
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset >= len(data):
            _fail("JPEG ends inside a marker.")
            return "jpg"  # unreachable
        marker = data[offset]
        offset += 1
        if marker == 0x00 or marker == 0xFF:
            continue
        if marker == 0xD9 or (0xD0 <= marker <= 0xD7):
            continue
        if offset + 2 > len(data):
            _fail("JPEG marker has a truncated length.")
            return "jpg"  # unreachable
        segment_length = int.from_bytes(data[offset : offset + 2], "big")
        if segment_length < 2 or offset + segment_length > len(data):
            _fail("JPEG segment length is invalid.")
            return "jpg"  # unreachable
        if marker in {0xC0, 0xC1, 0xC2, 0xC3}:
            saw_sof = True
        if marker == 0xDA:
            saw_sos = True
            offset += segment_length
            # Skip entropy-coded data to the next non-stuffed marker.
            while offset < len(data):
                if data[offset] == 0xFF:
                    if offset + 1 < len(data) and data[offset + 1] != 0x00:
                        break
                    offset += 2
                else:
                    offset += 1
            continue
        offset += segment_length

    if not saw_sof or not saw_sos:
        _fail("JPEG is missing a start-of-frame or scan marker.")
        return "jpg"  # unreachable
    return "jpg"


def _validate_webp(data: bytes) -> str:
    if len(data) < 20 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        _fail("WebP content is not a valid WebP image.")
        return "webp"  # unreachable
    riff_length = int.from_bytes(data[4:8], "little")
    if riff_length != len(data) - 8:
        _fail("WebP RIFF length is inconsistent with the file length.")
        return "webp"  # unreachable
    offset = 12
    seen_codec = False
    while offset + 8 <= len(data):
        chunk_length = int.from_bytes(data[offset + 4 : offset + 8], "little")
        chunk_type = data[offset : offset + 4]
        if offset + 8 + chunk_length > len(data):
            _fail("WebP chunk is truncated.")
            return "webp"  # unreachable
        if chunk_type in {b"VP8 ", b"VP8L", b"VP8X"}:
            seen_codec = True
        offset += 8 + chunk_length
        if chunk_length & 1:
            if offset >= len(data) or data[offset] != 0:
                _fail("WebP chunk has an invalid pad byte.")
                return "webp"  # unreachable
            offset += 1
    if offset != len(data) or not seen_codec:
        _fail("WebP has no valid image chunk or has trailing data.")
        return "webp"  # unreachable
    return "webp"


def _validate_filename(
    raw: str, allowed: dict[str, tuple[str, str, str]]
) -> str:
    if not isinstance(raw, str):
        _fail("A filename is required.")
        return ""  # unreachable
    name = raw.strip()
    if not name or name in {".", ".."}:
        _fail("A valid filename is required.")
        return ""  # unreachable
    if "/" in name or "\\" in name or "\x00" in name:
        _fail("Filename must not contain path separators or NUL bytes.")
        return ""  # unreachable
    if any(ord(character) < 32 for character in name):
        _fail("Filename must not contain control characters.")
        return ""  # unreachable
    if len(name) > 255 or len(name.encode("utf-8")) > 255:
        _fail("Filename is too long.")
        return ""  # unreachable
    extension = PurePosixPath(name).suffix.lower()
    if extension not in allowed:
        if allowed is _EXTENSIONS:
            _fail(
                "Unsupported file type. Allowed extensions: .stl, .3mf, .glb, "
                ".jpg, .jpeg, .png, .webp."
            )
        else:
            _fail("Unsupported model file type. Allowed extensions: .stl, .3mf, .glb.")
        return ""  # unreachable
    return name


def safe_original_filename(raw: str) -> str:
    """Return a display-safe basename, rejecting traversal/control characters."""
    return _validate_filename(raw, _EXTENSIONS)


def safe_model_filename(raw: str) -> str:
    """Return a display-safe basename for a real 3D model upload."""
    return _validate_filename(raw, _MODEL_EXTENSIONS)


def validate_asset(filename: str, data: bytes) -> AssetDetection:
    """Validate an uploaded file and return its canonical type/format/MIME."""
    name = safe_original_filename(filename)
    if not data:
        _fail("File is empty.")
        raise AssetValidationError("File is empty.")  # unreachable

    extension = Path(name).suffix.lower()
    asset_type, expected_format, mime_type = _EXTENSIONS[extension]
    validator = {
        "stl": _validate_stl,
        "3mf": _validate_3mf,
        "glb": _validate_glb,
        "jpg": _validate_jpeg,
        "png": _validate_png,
        "webp": _validate_webp,
    }[expected_format]
    detected = validator(data)
    if detected != expected_format:
        _fail("File content does not match its extension.")
    return AssetDetection(asset_type=asset_type, format=expected_format, mime_type=mime_type)


def validate_model_file(filename: str, data: bytes) -> AssetDetection:
    """Validate an owner-uploaded 3D model file.

    Only STL, 3MF and GLB are accepted.  The caller passes bytes that were
    already read from a storage key bounded by ``model_max_file_bytes``; this
    function never trusts the upload filename, content type or path.
    """
    name = safe_model_filename(filename)
    if not data:
        _fail("File is empty.")
        raise AssetValidationError("File is empty.")  # unreachable

    extension = Path(name).suffix.lower()
    _, expected_format, mime_type = _MODEL_EXTENSIONS[extension]
    validator = {
        "stl": _validate_stl,
        "3mf": _validate_3mf,
        "glb": _validate_glb,
    }[expected_format]
    detected = validator(data)
    if detected != expected_format:
        _fail("File content does not match its extension.")
    return AssetDetection(asset_type="3d_model", format=expected_format, mime_type=mime_type)
