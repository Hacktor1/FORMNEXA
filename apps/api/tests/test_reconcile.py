from pathlib import Path

import pytest

from app.services.reconcile import inventory


@pytest.mark.parametrize("name", ["assets", "custom"])
def test_inventory_read_only(tmp_path: Path, name: str):
    approved = tmp_path / name
    quarantine = (tmp_path if name == "assets" else approved) / "quarantine"
    for folder in (approved, quarantine):
        (folder / "ab").mkdir(parents=True)
    a, b, c, missing = [f"ab/{i:032x}.glb" for i in range(4)]
    (approved / a).write_bytes(b"abc")
    (quarantine / b).write_bytes(b"x")
    rows = [(a, "approved", 3), (b, "quarantine", 1)]
    assert not any(inventory(approved, rows).values())
    (approved / b).write_bytes(b"x")
    (approved / c).write_bytes(b"orphan")
    (quarantine / missing).symlink_to(approved / a)
    rows += [(missing, "approved", 2), (a, "approved", 1), (None, "approved", 3)]
    result = inventory(approved, rows)
    for field in ("duplicate_files", "duplicate_references", "orphans", "missing",
                  "wrong_root", "invalid_references", "size_mismatches", "unexpected_entries"):
        assert result[field] == 1
    assert result["orphan_bytes"] == 6
    assert (approved / c).read_bytes() == b"orphan"
    assert (quarantine / missing).is_symlink()
