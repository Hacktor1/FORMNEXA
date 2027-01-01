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
import struct
import zipfile
import zlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

MAX_3MF_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_3MF_ENTRIES = 4096
MAX_3MF_DIRECTORY_BYTES = 2 * 1024 * 1024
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
    ".kicad_pcb": ("pcb", "kicad_pcb", "application/octet-stream"),
    ".kicad_sch": ("pcb", "kicad_sch", "application/octet-stream"),
    ".kicad_mod": ("pcb", "kicad_mod", "application/octet-stream"),
    ".hex": ("firmware", "hex", "application/octet-stream"),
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


def _read_exact(stream, size: int, context: str) -> bytes:
    """Read exactly ``size`` bytes, failing the upload on a short stream."""
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = stream.read(min(remaining, 64 * 1024))
        if not chunk:
            _fail(context)
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_u16(stream) -> int:
    data = _read_exact(stream, 2, "The file ends inside a two-byte integer.")
    return int.from_bytes(data, "big")


def _skip(stream, size: int, context: str) -> None:
    remaining = size
    while remaining > 0:
        chunk = stream.read(min(remaining, 1024 * 1024))
        if not chunk:
            _fail(context)
        remaining -= len(chunk)


def _seek_end(stream) -> int:
    position = stream.tell()
    try:
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)
    except (AttributeError, OSError) as exc:
        _fail("The stored file is not seekable.")
    else:
        del position
        return size
    return 0  # unreachable


class _JpegCursor:
    """Small random-access-free reader with one-byte lookahead."""

    def __init__(self, stream, size: int) -> None:
        self.stream = stream
        self.size = size
        self.position = 0
        self._pending: bytes | None = None

    def read(self, size: int = 1) -> bytes:
        if size < 0:
            size = self.size - self.position
        if size == 0:
            return b""
        if self._pending is not None:
            if size == 1:
                byte = self._pending
                self._pending = None
                self.position += 1
                return byte
            # The parser only unreads one byte; fail rather than silently
            # change semantics if that invariant is ever broken.
            raise AssertionError("JPEG lookahead buffer underflow")
        if self.position >= self.size:
            return b""
        take = min(size, self.size - self.position, 64 * 1024)
        data = self.stream.read(take)
        if not data:
            return b""
        self.position += len(data)
        return data

    def unread(self, byte: bytes) -> None:
        if len(byte) != 1:
            raise ValueError("JPEG lookahead must hold one byte")
        self._pending = byte


def _jpeg_next_marker(cursor: _JpegCursor) -> int:
    while True:
        first = cursor.read(1)
        if not first:
            _fail("JPEG ends inside a marker.")
        if first != b"\xff":
            continue
        while True:
            second = cursor.read(1)
            if not second:
                _fail("JPEG ends inside a marker.")
            if second != b"\xff":
                break
        if second == b"\x00":
            # 0xFF00 is entropy stuffing and cannot start a marker.
            continue
        value = second[0]
        if 0xD0 <= value <= 0xD7:
            # Restart markers are allowed inside entropy data.
            continue
        return value


def _jpeg_skip(cursor: _JpegCursor, size: int, context: str) -> None:
    remaining = size
    while remaining > 0:
        data = cursor.read(min(remaining, 64 * 1024))
        if not data:
            _fail(context)
        remaining -= len(data)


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
    return _validate_3mf_stream(io.BytesIO(data), len(data))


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
    if not isinstance(asset, dict) or asset.get("version") not in ("2", "2.0"):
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
                ".jpg, .jpeg, .png, .webp, .kicad_pcb, .kicad_sch, .kicad_mod, .hex."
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


def _validate_binary_stl_stream(stream, size: int) -> str:
    if size < 84:
        _fail("STL content is not a valid binary or ASCII STL file.")
    header = _read_exact(stream, 84, "STL header is truncated.")
    triangle_count = int.from_bytes(header[80:84], "little")
    if triangle_count <= 0 or triangle_count > MAX_STL_TRIPLES:
        _fail("STL content is not a valid binary or ASCII STL file.")
    expected = 84 + triangle_count * 50
    if expected != size:
        _fail("STL content is not a valid binary or ASCII STL file.")
    _skip(stream, expected - 84, "STL data is truncated.")
    return "stl"


def _validate_ascii_stl_stream(stream, size: int) -> str:
    saw_solid = False
    saw_endsolid = False
    saw_facet_normal = False
    saw_vertex = False
    facets = 0
    end_facets = 0
    vertices = 0
    buffer = b""

    def consume_line(line: bytes) -> None:
        nonlocal saw_solid, saw_endsolid, saw_facet_normal, saw_vertex, facets, end_facets, vertices
        stripped = line.strip().lower()
        if not stripped:
            return
        tokens = stripped.split()
        if not saw_solid:
            saw_solid = tokens[0] == b"solid"
        if not saw_endsolid:
            saw_endsolid = tokens[0] == b"endsolid"
        if tokens[0] == b"facet":
            if len(tokens) > 1 and tokens[1] == b"normal":
                saw_facet_normal = True
            facets += 1
        elif tokens[0] == b"endfacet":
            end_facets += 1
        elif tokens[0] == b"vertex":
            saw_vertex = True
            vertices += 1

    while True:
        chunk = stream.read(64 * 1024)
        if not chunk:
            break
        if b"\x00" in chunk or any(byte > 127 for byte in chunk):
            _fail("STL content is not a valid binary or ASCII STL file.")
        buffer += chunk
        lines = buffer.split(b"\n")
        buffer = lines.pop()
        for line in lines:
            consume_line(line)
    if buffer:
        consume_line(buffer)

    if not saw_solid or not saw_endsolid:
        _fail("STL content is not a valid binary or ASCII STL file.")
    if not saw_facet_normal or not saw_vertex:
        _fail("STL content is not a valid binary or ASCII STL file.")
    if facets <= 0 or facets != end_facets or vertices != 3 * facets:
        _fail("STL content is not a valid binary or ASCII STL file.")
    return "stl"


def _validate_stl_stream(stream, size: int) -> str:
    # A binary STL header is exactly 84 bytes and its count must account for
    # the whole file.  If not, try the ASCII grammar; a binary file with a bad
    # count will fail the ASCII scan (NUL or non-ASCII bytes) as well.
    if size >= 84:
        position = stream.tell()
        try:
            if _validate_binary_stl_stream(stream, size) == "stl":
                return "stl"
        except AssetValidationError:
            stream.seek(position)
        # Fall through and try ASCII from the beginning.
        stream.seek(0)
        return _validate_ascii_stl_stream(stream, size)
    stream.seek(0)
    return _validate_ascii_stl_stream(stream, size)


def _validate_3mf_stream(stream, size: int) -> str:
    # Bound the central directory before ZipFile materializes every record.
    # Multi-disk and ZIP64 packages are outside the upload size policy.
    stream.seek(max(0, size - 65557))
    tail = stream.read(65557)
    pos = tail.rfind(b"PK\x05\x06")
    if pos < 0 or len(tail) - pos < 22:
        _fail("3MF archive directory is missing.")
    disk, start, local_count, count, length, offset, comment = struct.unpack_from(
        "<4H2IH", tail, pos + 4
    )
    if (disk or start or local_count != count or count > MAX_3MF_ENTRIES
            or length > MAX_3MF_DIRECTORY_BYTES or len(tail) - pos != 22 + comment
            or offset + length != size - 22 - comment
            or (pos >= 20 and tail[pos - 20:pos - 16] == b"PK\x06\x07")):
        _fail("3MF archive directory exceeds limits or is inconsistent.")
    stream.seek(0)
    try:
        with zipfile.ZipFile(stream) as archive:
            if len(archive.infolist()) != count:
                _fail("3MF archive directory count is inconsistent.")
            return _validate_3mf_package(archive)
    except (zipfile.BadZipFile, OSError, RuntimeError, UnicodeError, zlib.error, EOFError, LookupError):
        _fail("3MF is not a valid ZIP/3MF archive.")


def _validate_3mf_package(archive: zipfile.ZipFile) -> str:
    required = {"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"}
    names = set(archive.namelist())
    if len(names) != len(archive.infolist()):
        _fail("3MF archive contains duplicate entries.")
    if not required.issubset(names):
        _fail("3MF archive is missing its required package entries.")
    total_uncompressed = 0
    for info in archive.infolist():
        if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            _fail("3MF uses unsupported compression or encryption.")
        name = info.filename
        if name.startswith("/") or "\\" in name:
            _fail("3MF archive contains an unsafe entry path.")
        if ".." in PurePosixPath(name).parts:
            _fail("3MF archive contains a path-traversal entry.")
        total_uncompressed += info.file_size
        if total_uncompressed > MAX_3MF_UNCOMPRESSED_BYTES:
            _fail("3MF archive expands beyond the supported size limit.")
    model_info = next(
        info for info in archive.infolist()
        if info.filename == "3D/3dmodel.model"
    )
    if model_info.file_size > MAX_3MF_MODEL_XML_BYTES:
        _fail("3MF model XML exceeds the supported size.")
    try:
        root = None
        saw_root_end = False
        with archive.open("3D/3dmodel.model") as model_stream:
            for event, element in ET.iterparse(
                model_stream, events=("start", "end")
            ):
                if event == "start" and root is None:
                    root = element
                elif event == "end" and root is not None and element is root:
                    saw_root_end = True
    except ET.ParseError:
        _fail("3MF model document is not well-formed XML.")
    if not saw_root_end or root is None:
        _fail("3MF model document is not well-formed XML.")
    if root.tag.rsplit("}", 1)[-1] != "model":
        _fail("3MF model document is not a 3D model.")
    return "3mf"


def _validate_glb_stream(stream, size: int) -> str:
    if size < 20:
        _fail("GLB content is not a glTF binary asset.")
    header = _read_exact(stream, 12, "GLB header is truncated.")
    if header[:4] != b"glTF":
        _fail("GLB content is not a glTF binary asset.")
    version = int.from_bytes(header[4:8], "little")
    declared_length = int.from_bytes(header[8:12], "little")
    if version != 2 or declared_length != size:
        _fail("GLB header is inconsistent with the file length.")

    offset = 12
    saw_json = False
    saw_bin = False
    first_type = None
    document = None
    while offset < size:
        if offset + 8 > size:
            _fail("GLB has a truncated chunk header.")
        chunk_header = _read_exact(stream, 8, "GLB has a truncated chunk header.")
        chunk_length = int.from_bytes(chunk_header[0:4], "little")
        chunk_type = chunk_header[4:8]
        if offset + 8 + chunk_length > size:
            _fail("GLB chunk length exceeds the file.")
        if first_type is None:
            first_type = chunk_type
        if chunk_type == b"JSON":
            if length_too_big(chunk_length):
                _fail("GLB JSON chunk exceeds the supported size.")
            data = _read_exact(stream, chunk_length, "GLB JSON chunk is truncated.")
            if not saw_json:
                try:
                    document = json.loads(data.rstrip(b"\x00 \t\r\n"))
                except (ValueError, TypeError):
                    _fail("GLB JSON chunk is not valid JSON.")
                if not isinstance(document, dict):
                    _fail("GLB JSON chunk is not an object.")
                asset = document.get("asset")
                if not isinstance(asset, dict) or asset.get("version") not in ("2", "2.0"):
                    _fail("GLB asset version is not 2.")
                saw_json = True
        elif chunk_type == b"BIN\0":
            saw_bin = True
            _skip(stream, chunk_length, "GLB binary chunk is truncated.")
        else:
            _skip(stream, chunk_length, "GLB chunk is truncated.")
        offset += 8 + chunk_length

    if first_type != b"JSON" or not saw_json or not saw_bin:
        _fail("GLB is missing its JSON or binary chunk.")
    return "glb"


def length_too_big(size: int) -> bool:
    # Keep the JSON chunk bounded; the binary chunk and any other chunks are
    # streamed.  This mirrors the old single-document validation without
    # buffering the entire GLB.
    return size > 16 * 1024 * 1024


def _validate_png_stream(stream, size: int) -> str:
    signature = b"\x89PNG\r\n\x1a\n"
    if size < 33:
        _fail("PNG content is not a valid PNG image.")
    first = _read_exact(stream, 8, "PNG signature is truncated.")
    if first != signature:
        _fail("PNG content is not a valid PNG image.")
    offset = 8
    saw_ihdr = False
    saw_iend = False
    while offset < size:
        if offset + 8 > size:
            _fail("PNG chunk is truncated.")
        length = int.from_bytes(_read_exact(stream, 4, "PNG chunk length is truncated."), "big")
        chunk_type = _read_exact(stream, 4, "PNG chunk type is truncated.")
        if offset + 8 + length > size:
            _fail("PNG chunk is truncated.")
        first_data = bytearray()
        crc = zlib.crc32(chunk_type)
        remaining = length
        while remaining > 0:
            take = min(remaining, 64 * 1024)
            data = stream.read(take)
            if not data:
                _fail("PNG chunk is truncated.")
            if len(first_data) < 13:
                first_data.extend(data[: 13 - len(first_data)])
            crc = zlib.crc32(data, crc)
            remaining -= len(data)
        stored_crc = _read_exact(stream, 4, "PNG CRC is truncated.")
        if stored_crc != crc.to_bytes(4, "big"):
            _fail("PNG chunk CRC is invalid.")
        offset += 12 + length
        if chunk_type == b"IHDR":
            if length != 13 or saw_ihdr:
                _fail("PNG IHDR chunk is invalid or duplicated.")
            data = bytes(first_data)
            width = int.from_bytes(data[0:4], "big")
            height = int.from_bytes(data[4:8], "big")
            bit_depth = data[8]
            color_type = data[9]
            if width <= 0 or height <= 0:
                _fail("PNG image dimensions must be positive.")
            if bit_depth not in {1, 2, 4, 8, 16}:
                _fail("PNG bit depth is unsupported.")
            if color_type not in {0, 2, 3, 4, 6}:
                _fail("PNG colour type is unsupported.")
            saw_ihdr = True
        elif chunk_type == b"IEND":
            if length != 0:
                _fail("PNG IEND chunk has a non-zero length.")
            saw_iend = True
            break
    if not saw_ihdr or not saw_iend or offset != size:
        _fail("PNG image is truncated or has trailing data.")
    return "png"


def _validate_jpeg_stream(stream, size: int) -> str:
    cursor = _JpegCursor(stream, size)
    if cursor.read(2) != b"\xff\xd8":
        _fail("JPEG content is not a valid JPEG image.")
    marker = _jpeg_next_marker(cursor)
    saw_sof = False
    saw_sos = False
    while True:
        if marker == 0xD9:
            break
        if marker == 0xDA:
            saw_sos = True
            segment_length = _read_u16(cursor)
            if segment_length < 2:
                _fail("JPEG marker has a truncated length.")
            _jpeg_skip(cursor, segment_length - 2, "JPEG scan data is truncated.")
            marker = _jpeg_next_marker(cursor)
            continue
        if marker in {0xC0, 0xC1, 0xC2, 0xC3}:
            saw_sof = True
        segment_length = _read_u16(cursor)
        if segment_length < 2:
            _fail("JPEG marker has a truncated length.")
        _jpeg_skip(cursor, segment_length - 2, "JPEG segment is truncated.")
        marker = _jpeg_next_marker(cursor)
    if not saw_sof or not saw_sos:
        _fail("JPEG is missing a start-of-frame or scan marker.")
    if cursor.position != size:
        _fail("JPEG has trailing data after its EOI marker.")
    return "jpg"


def _validate_webp_stream(stream, size: int) -> str:
    if size < 20:
        _fail("WebP content is not a valid WebP image.")
    header = _read_exact(stream, 12, "WebP header is truncated.")
    if header[:4] != b"RIFF" or header[8:12] != b"WEBP":
        _fail("WebP content is not a valid WebP image.")
    riff_length = int.from_bytes(header[4:8], "little")
    if riff_length != size - 8:
        _fail("WebP RIFF length is inconsistent with the file length.")
    offset = 12
    seen_codec = False
    while offset < size:
        if offset + 8 > size:
            _fail("WebP chunk is truncated.")
        chunk_header = _read_exact(stream, 8, "WebP chunk header is truncated.")
        chunk_type = chunk_header[0:4]
        chunk_length = int.from_bytes(chunk_header[4:8], "little")
        if offset + 8 + chunk_length > size:
            _fail("WebP chunk is truncated.")
        if chunk_type in {b"VP8 ", b"VP8L", b"VP8X"}:
            seen_codec = True
        _skip(stream, chunk_length, "WebP chunk is truncated.")
        offset += 8 + chunk_length
        if chunk_length & 1:
            pad = stream.read(1)
            if pad != b"\x00":
                _fail("WebP chunk has an invalid pad byte.")
            offset += 1
    if offset != size or not seen_codec:
        _fail("WebP has no valid image chunk or has trailing data.")
    return "webp"


def validate_asset_stream(filename: str, stream) -> AssetDetection:
    """Validate an uploaded file from a seekable stream.

    The stream is not loaded as a whole.  Format-specific parsers read headers
    and chunked data; entropy-coded image data is skipped while checking markers.
    """
    name = safe_original_filename(filename)
    if stream is None:
        _fail("A file stream is required.")
    try:
        size = _seek_end(stream)
    except AssetValidationError:
        raise
    if size <= 0:
        _fail("File is empty.")
    extension = Path(name).suffix.lower()
    asset_type, expected_format, mime_type = _EXTENSIONS[extension]
    if asset_type in ("pcb", "firmware"):
        from app.services.electronics import valid_board, valid_hex
        if size > 8 * 1024 * 1024 or '"' in name:
            _fail("Invalid electronics filename or size over 8 MiB.")
        stream.seek(0)
        data = stream.read(size)
        if not (valid_board(data, expected_format) if asset_type == "pcb" else valid_hex(data)):
            _fail("Invalid KiCad document or Intel HEX file.")
        return AssetDetection(asset_type, expected_format, mime_type)
    validator = {
        "stl": _validate_stl_stream,
        "3mf": _validate_3mf_stream,
        "glb": _validate_glb_stream,
        "jpg": _validate_jpeg_stream,
        "png": _validate_png_stream,
        "webp": _validate_webp_stream,
    }[expected_format]
    detected = validator(stream, size)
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
