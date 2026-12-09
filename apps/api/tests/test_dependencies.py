"""Dependency-pin regressions for the authentication hardening.

The password hasher must be present in every supported installation path:
the API metadata, the root metadata, the pip requirements lock and both uv
lockfiles.  A missing entry in any one path is enough to break production,
the Docker image or CI even when the development environment happens to have
the package installed.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
ARGON2_PIN = "argon2-cffi==25.1.0"


def _project_dependencies(path: Path) -> list[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return data["project"]["dependencies"]


def _uv_package_versions(path: Path) -> dict[str, str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {package["name"]: package["version"] for package in data.get("package", [])}


def test_argon2_pinned_in_api_project_metadata():
    assert ARGON2_PIN in _project_dependencies(ROOT / "apps/api/pyproject.toml")


def test_argon2_pinned_in_root_project_metadata():
    assert ARGON2_PIN in _project_dependencies(ROOT / "pyproject.toml")


def test_argon2_pinned_in_requirements_lock():
    lines = (ROOT / "requirements.lock.txt").read_text(encoding="utf-8").splitlines()
    assert ARGON2_PIN in lines


@pytest.mark.parametrize(
    ("lockfile", "label"),
    [
        (ROOT / "apps/api/uv.lock", "apps/api/uv.lock"),
        (ROOT / "uv.lock", "uv.lock"),
    ],
)
def test_argon2_pinned_in_uv_lock(lockfile: Path, label: str):
    assert _uv_package_versions(lockfile).get("argon2-cffi") == "25.1.0", label