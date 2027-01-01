"""Read-only inventory of local upload storage. Run with python -m app.services.reconcile."""
from __future__ import annotations

import json
import stat
import time
from collections import Counter
from pathlib import Path
from typing import Iterable

from sqlalchemy import select

from app.services.storage import LocalAssetStorage


def inventory(root: Path, records: Iterable[tuple[str | None, str, int]]) -> dict[str, int]:
    """Report counts only. Never open blobs, follow links or mutate storage."""
    quarantine = root.parent / "quarantine" if root.name == "assets" else root / "quarantine"
    metrics = dict.fromkeys((
        "orphans", "orphan_bytes", "oldest_orphan_seconds", "missing",
        "duplicate_files", "duplicate_references", "wrong_root",
        "size_mismatches", "invalid_references", "unexpected_entries",
    ), 0)
    expected = {}
    references: Counter[str] = Counter()
    for key, area, size in records:
        if not key or not LocalAssetStorage._KEY_RE.fullmatch(key) or area not in ("approved", "quarantine"):
            metrics["invalid_references"] += 1
            continue
        references[key] += 1
        expected[area, key] = size
    metrics["duplicate_references"] = sum(count - 1 for count in references.values())
    seen = set()
    now = time.time()
    for area, folder in (("approved", root), ("quarantine", quarantine)):
        if not stat.S_ISDIR(folder.lstat().st_mode):
            raise ValueError("Storage root is not a directory")
        for shard in folder.iterdir():
            if shard == quarantine:
                continue
            if not stat.S_ISDIR(shard.lstat().st_mode):
                metrics["unexpected_entries"] += 1
                continue
            for entry in shard.iterdir():
                key = entry.relative_to(folder).as_posix()
                info = entry.lstat()
                if not stat.S_ISREG(info.st_mode) or not LocalAssetStorage._KEY_RE.fullmatch(key):
                    metrics["unexpected_entries"] += 1
                    continue
                if key in seen:
                    metrics["duplicate_files"] += 1
                seen.add(key)
                if key not in references:
                    metrics["orphans"] += 1
                    metrics["orphan_bytes"] += info.st_size
                    metrics["oldest_orphan_seconds"] = max(
                        metrics["oldest_orphan_seconds"], int(now - info.st_mtime)
                    )
                elif (area, key) not in expected:
                    metrics["wrong_root"] += 1
                elif expected[area, key] != info.st_size:
                    metrics["size_mismatches"] += 1
    metrics["missing"] = len(references.keys() - seen)
    return metrics


def main() -> int:
    from app.core.config import settings
    from app.db.models import ModelFile, ProjectAsset
    from app.db.session import SessionLocal

    query = select(
        ProjectAsset.storage_key, ProjectAsset.storage_root, ProjectAsset.size_bytes
    ).union_all(select(ModelFile.storage_key, ModelFile.storage_root, ModelFile.size))
    try:
        with SessionLocal() as db:
            report = inventory(settings.asset_storage_root, db.execute(query))
    except (OSError, ValueError):
        print(json.dumps({"error": "inventory_incomplete"}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return int(any(report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
