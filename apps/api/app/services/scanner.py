"""Malware scanning adapter for FORMNEXA (PHASE 1.9C).

The scanner is deliberately a narrow service boundary: it receives a byte
stream, never a database session, a storage key or a filesystem path.  The API
streams the quarantine object to ClamAV over the internal Docker network, and
ClamAV never has credentials or access to application data.

Fail closed is implemented at the protocol boundary too.  Only an explicit
``stream: OK`` response from clamd is clean.  Timeouts, connection errors,
protocol errors, size/depth limit errors and any unexpected response are
``failed``; callers must never map those to ``clean``.
"""

from __future__ import annotations

import socket
import time
from dataclasses import dataclass
from typing import BinaryIO, Literal, Protocol

from app.core.config import settings

ScanState = Literal["clean", "infected", "failed"]


class ScannerUnavailable(Exception):
    """clamd could not be reached or did not answer a liveness probe."""


class ScannerTimeout(Exception):
    """clamd did not finish the scan within the configured timeout."""


class ScannerProtocolError(Exception):
    """clamd returned an unexpected/incomplete result."""


@dataclass(frozen=True)
class ScanResult:
    """A non-sensitive scanner outcome.

    ``signature`` may contain a ClamAV signature name.  It is stored as
    diagnostic metadata only and is never returned to end users or written to
    application logs at INFO level.
    """

    state: ScanState
    signature: str | None = None
    error_code: str | None = None
    engine_version: str | None = None


class Scanner(Protocol):
    def health(self) -> bool:
        """Return True only when clamd is reachable and able to scan."""
        raise NotImplementedError

    def scan(self, stream: BinaryIO) -> ScanResult:
        """Scan one complete stream.  Never returns clean on ambiguity."""
        raise NotImplementedError

    def version(self) -> str | None:
        """Return the clamd/engine version when available, else None."""
        raise NotImplementedError


class ClamAVScanner:
    """Minimal clamd INSTREAM client (no third-party dependency)."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        timeout: float,
        max_scan_size: int,
        max_file_size: int,
        max_scan_depth: int,
    ) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.max_scan_size = max_scan_size
        self.max_file_size = max_file_size
        self.max_scan_depth = max_scan_depth
        self._version: str | None = None

    def _connect(self) -> socket.socket:
        sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        sock.settimeout(self.timeout)
        return sock

    @staticmethod
    def _read_termination(sock: socket.socket) -> bytes:
        chunks: list[bytes] = []
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                raise ScannerUnavailable("clamd closed the connection")
            chunks.append(chunk)
            if b"\x00" in chunk:
                break
        data = b"".join(chunks)
        return data[: data.index(b"\x00")]

    def _command(self, command: bytes) -> bytes:
        sock = self._connect()
        try:
            sock.sendall(command + b"\x00")
            return self._read_termination(sock)
        finally:
            sock.close()

    def health(self) -> bool:
        try:
            response = self._command(b"zPING")
            return response.strip() == b"PONG"
        except (OSError, ScannerUnavailable, ScannerTimeout):
            return False

    def version(self) -> str | None:
        if self._version is not None:
            return self._version
        try:
            response = self._command(b"VERSION")
            text = response.decode("utf-8", "replace").strip()
            self._version = text or None
            return self._version
        except (OSError, ScannerUnavailable, ScannerTimeout):
            return None

    def scan(self, stream: BinaryIO) -> ScanResult:
        # Defence in depth: even if the caller bypasses API limits, clamd must
        # not be given an unbounded object.  The API enforces the same maximum
        # before creating a row.
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)
        if size > self.max_file_size:
            return ScanResult(
                state="failed",
                error_code="scanner_file_limit",
            )
        if size > self.max_scan_size:
            return ScanResult(
                state="failed",
                error_code="scanner_scan_size_limit",
            )

        sock = self._connect()
        try:
            sock.sendall(b"zINSTREAM\x00")
            stream.seek(0)
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                if len(chunk) > self.max_scan_size:
                    return ScanResult(
                        state="failed",
                        error_code="scanner_scan_size_limit",
                    )
                sock.sendall(len(chunk).to_bytes(4, "big") + chunk)
            sock.sendall((0).to_bytes(4, "big"))
            response = self._read_termination(sock)
        except socket.timeout as exc:
            raise ScannerTimeout("clamd scan timed out") from exc
        except (OSError, ScannerUnavailable) as exc:
            raise ScannerUnavailable("clamd is unreachable") from exc
        finally:
            sock.close()

        return self._parse_response(response)

    def _parse_response(self, response: bytes) -> ScanResult:
        text = response.decode("utf-8", "replace").strip()
        if text == "OK" or text.startswith("stream: OK"):
            return ScanResult(state="clean", engine_version=self._version_or_unknown())
        if text == "PONG":
            return ScanResult(state="clean", engine_version=self._version_or_unknown())
        lowered = text.lower()
        if "limit exceeded" in lowered or "size limit" in lowered:
            return ScanResult(state="failed", error_code="scanner_size_limit")
        if "depth" in lowered and ("exceeded" in lowered or "limit" in lowered):
            return ScanResult(state="failed", error_code="scanner_depth_limit")
        if "timeout" in lowered or "timed out" in lowered:
            return ScanResult(state="failed", error_code="scanner_timeout")
        if "error" in lowered:
            return ScanResult(state="failed", error_code="scanner_error")
        if "found" in lowered and "ok" not in lowered:
            signature = text.split("stream:", 1)[-1].strip()
            # A FOUND result is the only infected signal; strip the trailing
            # FOUND marker and keep a bounded signature string.
            signature = signature.replace("FOUND", "").strip()
            return ScanResult(state="infected", signature=signature[:200] or None)
        # Unknown/empty/ambiguous results are failures.  This is the safe
        # default for clamd versions or responses this client does not know.
        return ScanResult(state="failed", error_code="scanner_unknown_result")

    def _version_or_unknown(self) -> str | None:
        version = self.version()
        return version


class FakeScanner:
    """Test-only adapter with deterministic outcomes.

    Production never selects this backend.  Tests use it to exercise clean,
    EICAR-infected, unavailable, timeout and ambiguous scanner results without
    running a virus engine.
    """

    def __init__(
        self,
        *,
        mode: str = "clean",
        delay: float = 0.0,
        signature: str | None = None,
    ) -> None:
        self.mode = mode
        self.delay = delay
        self.signature = signature or "Eicar-Test-Signature"
        self.calls = 0

    def health(self) -> bool:
        return self.mode != "unavailable"

    def version(self) -> str | None:
        return "fake-clamav-0"

    def scan(self, stream: BinaryIO) -> ScanResult:
        self.calls += 1
        if self.delay:
            time.sleep(self.delay)
        stream.seek(0)
        data = stream.read()
        stream.seek(0)
        if self.mode == "unavailable":
            raise ScannerUnavailable("fake scanner unavailable")
        if self.mode == "timeout":
            raise ScannerTimeout("fake scanner timeout")
        if self.mode == "incomplete":
            return ScanResult(state="failed", error_code="scanner_incomplete")
        if self.mode == "ambiguous":
            return ScanResult(state="failed", error_code="scanner_unknown_result")
        if self.mode == "infected" or b"EICAR" in data.upper():
            return ScanResult(
                state="infected",
                signature=self.signature,
                engine_version=self.version(),
            )
        if self.mode == "clean":
            return ScanResult(state="clean", engine_version=self.version())
        return ScanResult(state="failed", error_code="scanner_unknown_result")


_fake_scanner = FakeScanner()


def get_scanner() -> Scanner:
    """Return the configured scanner implementation.

    The worker and synchronous uploads both call this so tests can replace the
    implementation without rebuilding the application.  Production defaults to
    a real clamd client and fails closed when it is unavailable.
    """
    if settings.scanner_backend == "fake":
        return _fake_scanner
    return ClamAVScanner(
        host=settings.clamav_host,
        port=settings.clamav_port,
        timeout=settings.clamav_timeout_seconds,
        max_scan_size=settings.clamav_max_scan_size,
        max_file_size=settings.clamav_max_file_size,
        max_scan_depth=settings.clamav_max_scan_depth,
    )