"""Asset storage abstraction and the local filesystem implementation.

File bytes never live in PostgreSQL.  The public API only sees the random
storage key and a URL; absolute paths are never serialised.

Today this is a local filesystem backend rooted outside the web root.  The
:class:`AssetStorage` interface is deliberately small so an S3-compatible
implementation can replace :class:`LocalAssetStorage` without changing routes
or the asset service.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol

from app.core.config import settings


class StorageLimitExceeded(Exception):
    """An upload exceeded the configured maximum size."""

    def __init__(self, limit_bytes: int) -> None:
        super().__init__("Upload exceeds the storage size limit")
        self.limit_bytes = limit_bytes


@dataclass(frozen=True)
class StoredFile:
    """Result of persisting an uploaded stream."""

    key: str
    size: int
    sha256: str


class AssetStorage(Protocol):
    def save(self, data: bytes, extension: str) -> tuple[str, int]:
        """Persist bytes and return ``(random_key, size_bytes)``."""
        raise NotImplementedError

    def save_stream(
        self, stream: BinaryIO, extension: str, max_bytes: int, *,
        quarantine: bool = False
    ) -> StoredFile:
        """Stream-upload bytes with a hard per-upload size limit."""
        raise NotImplementedError

    def open(self, key: str, *, quarantine: bool = False) -> BinaryIO:
        """Open a stored file for reading."""
        raise NotImplementedError

    def delete(self, key: str, *, quarantine: bool = False) -> None:
        """Delete a stored file; missing files are not an error."""
        raise NotImplementedError

    def exists(self, key: str, *, quarantine: bool = False) -> bool:
        """Return whether the key exists."""
        raise NotImplementedError

    def move(self, key: str, *, from_quarantine: bool) -> None:
        """Move a blob between quarantine and approved storage."""
        raise NotImplementedError


class LocalAssetStorage:
    """Local storage with a random, server-generated key per file.

    Keys are two-level directory names (``xx/<32 hex><extension>``) so the
    filesystem does not accumulate millions of entries in one directory.
    """

    _KEY_RE = re.compile(r"^[0-9a-f]{2}/[0-9a-f]{32}\.[A-Za-z0-9]{1,10}$")
    _EXTENSION_RE = re.compile(r"^\.[A-Za-z0-9]{1,10}$")

    def __init__(
        self, root: Path | str, quarantine_root: Path | str | None = None
    ) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        # Quarantine is a separate root, not a subdirectory exposed by the
        # public storage API.  The default keeps it beside an "assets" root;
        # custom roots fall back to an explicit sibling directory so a file
        # can never be served from the approved root by a storage-key mistake.
        if quarantine_root is None:
            quarantine_root = (
                self.root.parent / "quarantine"
                if self.root.name == "assets"
                else self.root / "quarantine"
            )
        self.quarantine_root = Path(quarantine_root).expanduser().resolve()
        if self.quarantine_root == self.root:
            raise ValueError("Quarantine root must differ from approved storage root")
        self.quarantine_root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str, root: Path) -> Path:
        if not self._KEY_RE.fullmatch(key):
            raise ValueError("Invalid storage key")
        path = (root / key).resolve()
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise ValueError("Storage key escapes the storage root") from exc
        return path

    def _path(self, key: str, *, quarantine: bool) -> Path:
        return self._resolve(key, self.quarantine_root if quarantine else self.root)

    def save(self, data: bytes, extension: str) -> tuple[str, int]:
        if not self._EXTENSION_RE.fullmatch(extension):
            raise ValueError("Invalid storage extension")
        directory = self.root / uuid.uuid4().hex[:2]
        directory.mkdir(parents=True, exist_ok=True)
        key = f"{directory.name}/{uuid.uuid4().hex}{extension.lower()}"
        target = self._resolve(key)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=directory, prefix=".tmp-", delete=False
            ) as temporary:
                temp_path = Path(temporary.name)
                temporary.write(data)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temp_path, target)
            temp_path = None
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        return key, len(data)

    def save_stream(
        self, stream: BinaryIO, extension: str, max_bytes: int, *,
        quarantine: bool = False
    ) -> StoredFile:
        """Copy ``stream`` to a random key, enforcing the size limit while reading.

        The copy is buffered on disk in a temporary file and atomically renamed
        only after the complete stream has been read.  If the limit is
        exceeded, the temporary file is removed and no final key is returned.
        """
        if not self._EXTENSION_RE.fullmatch(extension):
            raise ValueError("Invalid storage extension")
        root = self.quarantine_root if quarantine else self.root
        directory = root / uuid.uuid4().hex[:2]
        directory.mkdir(parents=True, exist_ok=True)
        key = f"{directory.name}/{uuid.uuid4().hex}{extension.lower()}"
        target = self._resolve(key, root)
        temp_path: Path | None = None
        hasher = hashlib.sha256()
        size = 0
        try:
            with tempfile.NamedTemporaryFile(
                dir=directory, prefix=".tmp-", delete=False
            ) as temporary:
                temp_path = Path(temporary.name)
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise StorageLimitExceeded(max_bytes)
                    temporary.write(chunk)
                    hasher.update(chunk)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temp_path, target)
            temp_path = None
            return StoredFile(key=key, size=size, sha256=hasher.hexdigest())
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            try:
                directory.rmdir()
            except OSError:
                pass

    def open(self, key: str, *, quarantine: bool = False) -> BinaryIO:
        path = self._path(key, quarantine=quarantine)
        if not path.is_file():
            raise FileNotFoundError(key)
        return path.open("rb")

    def delete(self, key: str, *, quarantine: bool = False) -> None:
        self._path(key, quarantine=quarantine).unlink(missing_ok=True)

    def exists(self, key: str, *, quarantine: bool = False) -> bool:
        try:
            return self._path(key, quarantine=quarantine).is_file()
        except ValueError:
            return False

    def move(self, key: str, *, from_quarantine: bool) -> None:
        """Move a blob between quarantine and approved storage.

        A same-filesystem rename is atomic.  Across filesystems the data is
        copied and fsynced before the source is removed; the source remains
        until the destination is complete, so a crash never leaves a missing
        approved object that the database already points to.
        """
        source_root = self.quarantine_root if from_quarantine else self.root
        destination_root = self.root if from_quarantine else self.quarantine_root
        source = self._resolve(key, source_root)
        destination = self._resolve(key, destination_root)
        if source == destination:
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source == destination:
            return
        try:
            os.replace(source, destination)
            return
        except OSError:
            # Different filesystem: copy first, then remove the source only
            # after the destination is complete.
            temporary = destination.with_name(f".tmp-{uuid.uuid4().hex}")
            try:
                with source.open("rb") as src, temporary.open("wb") as dst:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        dst.write(chunk)
                    dst.flush()
                    os.fsync(dst.fileno())
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)
            source.unlink(missing_ok=True)


def get_asset_storage() -> AssetStorage:
    """Return the configured storage backend.

    Replace this factory with an S3 implementation when the deployment moves
    object storage; keep returning the same interface.
    """
    return LocalAssetStorage(settings.asset_storage_root)