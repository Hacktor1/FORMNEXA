"""PHASE 1.9C quarantine scan orchestration.

Uploads are committed in PRIVATE QUARANTINE with scan_state='pending'.  A
worker atomically claims a row, streams it to ClamAV, and records one of
clean/infected/failed.  Only clean rows are moved to approved storage and only
clean rows can be published/served.  The lease makes a crashed worker safe:
an expired lease is reclaimable, and the result is written by scan_id so a
duplicate worker cannot overwrite a newer result.
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import BinaryIO

from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Model, ModelFile, ProjectAsset
from app.db.session import SessionLocal
from app.services.scanner import (
    ScanResult,
    Scanner,
    ScannerTimeout,
    ScannerProtocolError,
    ScannerUnavailable,
    get_scanner,
)
from app.services.storage import get_asset_storage

logger = logging.getLogger(__name__)

PENDING = "pending"
SCANNING = "scanning"
CLEAN = "clean"
INFECTED = "infected"
FAILED = "failed"
APPROVED = "approved"
QUARANTINE = "quarantine"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _retry_delay(attempts: int) -> timedelta:
    # Bounded exponential backoff, capped at five minutes.
    return timedelta(seconds=min(300, 15 * (2 ** max(0, attempts - 1))))


def _claim(db: Session, model: type[ProjectAsset] | type[ModelFile]) -> object | None:
    now = utcnow()
    candidate = db.scalar(
        select(model.id)
        .where(
            or_(
                and_(
                    model.scan_state.in_((PENDING, FAILED)),
                    model.scan_attempts < settings.scan_max_attempts,
                    or_(
                        model.scan_next_attempt_at.is_(None),
                        model.scan_next_attempt_at <= now,
                    ),
                ),
                and_(
                    model.scan_state == SCANNING,
                    model.scan_attempts < settings.scan_max_attempts,
                    model.scan_lease_expires_at.is_not(None),
                    model.scan_lease_expires_at < now,
                ),
            )
        )
        .order_by(model.id)
        .limit(1)
    )
    if candidate is None:
        return None

    claim_id = uuid.uuid4().hex
    result = db.execute(
        update(model)
        .where(
            model.id == candidate,
            or_(
                and_(
                    model.scan_state.in_((PENDING, FAILED)),
                    model.scan_attempts < settings.scan_max_attempts,
                    or_(
                        model.scan_next_attempt_at.is_(None),
                        model.scan_next_attempt_at <= now,
                    ),
                ),
                and_(
                    model.scan_state == SCANNING,
                    model.scan_attempts < settings.scan_max_attempts,
                    model.scan_lease_expires_at.is_not(None),
                    model.scan_lease_expires_at < now,
                ),
            ),
        )
        .values(
            scan_state=SCANNING,
            scan_started_at=now,
            scan_lease_expires_at=now + timedelta(seconds=settings.scan_lease_seconds),
            scan_id=claim_id,
            scan_attempts=model.scan_attempts + 1,
            scan_next_attempt_at=None,
            scan_error=None,
        )
    )
    if result.rowcount != 1:
        # Another worker won the race; retry on the next loop iteration.
        db.rollback()
        return None
    db.commit()
    row = db.get(model, candidate)
    assert row is not None
    return row


def _open_for_scan(row: ProjectAsset | ModelFile) -> BinaryIO:
    storage = get_asset_storage()
    # A legacy upload or a crash between promotion and commit can leave
    # pending bytes in approved storage. Restore quarantine before scanning
    # so the normal clean/failed paths always operate on the scanned copy.
    approved = storage.exists(row.storage_key)
    quarantined = storage.exists(row.storage_key, quarantine=True)
    if approved and quarantined:
        raise ValueError("Ambiguous storage copies require reconciliation")
    if row.storage_root == QUARANTINE and approved:
        storage.move(row.storage_key, from_quarantine=False)
        quarantined = True
    if quarantined:
        return storage.open(row.storage_key, quarantine=True)
    if approved:
        return storage.open(row.storage_key)
    raise FileNotFoundError(row.storage_key)


def _scan_row(
    row: ProjectAsset | ModelFile, scanner: Scanner
) -> ScanResult:
    try:
        stream = _open_for_scan(row)
    except FileNotFoundError:
        return ScanResult(state="failed", error_code="storage_missing")
    except Exception:
        logger.exception("Unable to open scanned asset %s", row.id)
        return ScanResult(state="failed", error_code="storage_error")
    try:
        with stream:
            return scanner.scan(stream)
    except ScannerTimeout:
        return ScanResult(state="failed", error_code="scanner_timeout")
    except ScannerUnavailable:
        return ScanResult(state="failed", error_code="scanner_unavailable")
    except ScannerProtocolError:
        return ScanResult(state="failed", error_code="scanner_protocol_error")
    except Exception:
        logger.exception("Scanner failed for asset %s", row.id)
        return ScanResult(state="failed", error_code="scanner_error")


def _finalize(
    db: Session,
    row: ProjectAsset | ModelFile,
    claim_id: str,
    result: ScanResult,
) -> bool:
    """Record a result, moving clean blobs to approved storage.

    Returns False when the row is no longer owned by this claim (for example a
    duplicate worker reclaimed it after a lease expiry).
    """
    current = db.execute(
        select(type(row)).where(type(row).id == row.id, type(row).scan_id == claim_id)
    ).scalar_one_or_none()
    if current is None:
        db.rollback()
        return False

    if result.state == CLEAN:
        if current.storage_root == QUARANTINE:
            try:
                get_asset_storage().move(
                    current.storage_key, from_quarantine=True
                )
                current.storage_root = APPROVED
            except Exception:
                logger.exception(
                    "Failed to move clean asset %s from quarantine", current.id
                )
                result = ScanResult(
                    state="failed", error_code="storage_move_failed"
                )
                current.storage_root = QUARANTINE
        else:
            current.storage_root = APPROVED
    elif current.storage_root == APPROVED:
        # An infected/failed object must never remain in approved storage.
        try:
            get_asset_storage().move(current.storage_key, from_quarantine=False)
            current.storage_root = QUARANTINE
        except Exception:
            logger.exception(
                "Failed to move failed asset %s to quarantine", current.id
            )
            # Keep the metadata truthful.  The scan state is failed, so every
            # public path is blocked; the object is not served while the move
            # retry is attempted by a later operation/recovery.
            current.storage_root = APPROVED
    else:
        current.storage_root = QUARANTINE

    current.scan_state = result.state
    current.scan_completed_at = utcnow()
    current.scan_engine = "clamav"
    current.scan_version = result.engine_version
    current.scan_result = (
        "ok" if result.state == CLEAN else result.state
    )
    current.scan_error = result.error_code if result.state == FAILED else None
    if result.state == FAILED and current.scan_attempts < settings.scan_max_attempts:
        current.scan_next_attempt_at = utcnow() + _retry_delay(current.scan_attempts)
    else:
        current.scan_next_attempt_at = None
    db.flush()
    return True


def _process(
    db: Session,
    row: ProjectAsset | ModelFile,
    claim_id: str,
    scanner: Scanner,
) -> None:
    result = _scan_row(row, scanner)
    _finalize(db, row, claim_id, result)


def scan_one_asset(scanner: Scanner | None = None) -> bool:
    scanner = scanner or get_scanner()
    with SessionLocal() as db:
        row = _claim(db, ProjectAsset)
        if row is None:
            return False
        assert isinstance(row, ProjectAsset)
        _process(db, row, row.scan_id or "", scanner)
        db.commit()
        return True


def scan_one_model_file(scanner: Scanner | None = None) -> bool:
    scanner = scanner or get_scanner()
    with SessionLocal() as db:
        row = _claim(db, ModelFile)
        if row is None:
            return False
        assert isinstance(row, ModelFile)
        _process(db, row, row.scan_id or "", scanner)
        db.commit()
        return True


def scan_now(
    db: Session,
    row: ProjectAsset | ModelFile,
    scanner: Scanner | None = None,
) -> ProjectAsset | ModelFile:
    """Synchronous path used by tests/small deployments and recovery."""
    scanner = scanner or get_scanner()
    now = utcnow()
    claim_id = uuid.uuid4().hex
    row.scan_state = SCANNING
    row.scan_started_at = now
    row.scan_lease_expires_at = now + timedelta(
        seconds=settings.scan_lease_seconds
    )
    row.scan_id = claim_id
    row.scan_attempts = (row.scan_attempts or 0) + 1
    row.scan_next_attempt_at = None
    row.scan_error = None
    # Keep the quota lock until the upload transaction finishes.
    db.flush()
    _process(db, row, claim_id, scanner)
    db.refresh(row)
    return row


def scan_worker_loop(stop_event=None) -> None:
    """Claim and scan one queued item at a time.

    A single in-flight scan per worker keeps CPU/disk usage predictable.  The
    DB lease plus scan_id updates make multiple workers safe; if the process
    dies, an expired lease is reclaimed after scan_lease_seconds.
    """
    pause = stop_event.wait if stop_event is not None else time.sleep
    while stop_event is None or not stop_event.is_set():
        try:
            scanner = get_scanner()
            if not scanner.health():
                pause(settings.scan_poll_interval_seconds)
                continue
            if scan_one_asset(scanner) or scan_one_model_file(scanner):
                continue
            pause(settings.scan_poll_interval_seconds)
        except Exception:
            logger.exception("Scan worker iteration failed")
            pause(settings.scan_poll_interval_seconds)