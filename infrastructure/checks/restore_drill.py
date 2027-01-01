"""Offline physical restore drill. Creates only disposable clusters and fake data."""
import os
from pathlib import Path
import shutil
import secrets
import socket
import subprocess
import sys
import tempfile
from contextlib import contextmanager

API = Path(__file__).resolve().parents[2] / "apps" / "api"


def run(*args, **kwargs):
    subprocess.run(args, check=True, cwd=API, **kwargs)


@contextmanager
def server(root, port):
    pg = root / "db"
    try:
        run("pg_ctl", "-D", pg, "-l", root / "server.log", "-w", "-o",
            f"-h 127.0.0.1 -k '' -p {port} -c max_connections=40 "
            "-c dynamic_shared_memory_type=mmap -c shared_buffers=16MB", "start")
    except subprocess.CalledProcessError:
        print((root / "server.log").read_text(), file=sys.stderr)
        raise
    try:
        yield
    finally:
        run("pg_ctl", "-D", pg, "-m", "fast", "-w", "stop")


def drill():
    if sys.flags.optimize:
        raise RuntimeError("Run with assertions enabled")
    version = subprocess.check_output(["postgres", "--version"], text=True)
    if " 17." not in version:
        raise RuntimeError("Use PostgreSQL 17 binaries")
    with tempfile.TemporaryDirectory(prefix="fnx-", dir="/tmp") as tmp:
        base = Path(tmp)
        src, snapshot, restored = (base / name for name in ("source", "snapshot", "restore"))
        src.mkdir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        password = secrets.token_hex(24)
        pwfile = base / "init-key"
        pwfile.write_text(password)
        pwfile.chmod(0o600)
        env = dict(os.environ, APP_ENV="test", EMAIL_MODE="none",
                   FORMNEXA_SCAN_WORKER_ENABLED="false", FORMNEXA_SCANNER_BACKEND="fake",
                   FORMNEXA_SCAN_MODE="sync", PYTHONPATH=str(API / "tests"),
                   DATABASE_URL=f"postgresql+psycopg://drill@127.0.0.1:{port}/postgres", PGPASSWORD=password,
                   FORMNEXA_ASSET_STORAGE_ROOT=str(src / "assets"))
        env.pop("TEST_DATABASE_URL", None)
        run("initdb", "-D", src / "db", "-U", "drill", "--auth-local=reject", "--pwfile", pwfile,
            "--auth-host=scram-sha-256", "--encoding=UTF8", "--locale=C", stdout=subprocess.DEVNULL)
        pwfile.unlink()
        with server(src, port):
            run(sys.executable, "-m", "alembic", "upgrade", "head", env=env)
            run(sys.executable, "-c", SEED, env=env)
        shutil.copytree(src, snapshot)
        shutil.copytree(snapshot, restored)
        env["FORMNEXA_ASSET_STORAGE_ROOT"] = str(restored / "assets")
        with server(restored, port):
            run(sys.executable, "-m", "app.services.reconcile", env=env)
            run(sys.executable, "-c", VERIFY, env=env)
            if "--suite" in sys.argv:
                env["TEST_DATABASE_URL"] = env["DATABASE_URL"]
                run(sys.executable, "-m", "pytest", "-o", "addopts=", "-q", "--tb=no", env=env)


COMMON = """
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.services.email import get_email_sender
from content_helpers import ContentFakeEmailSender
from test_malware_scanning import _project, _upload_asset, _stl, _publish_public_project
from app.db.session import SessionLocal
from app.db.models import ProjectAsset
from app.services.storage import get_asset_storage
from sqlalchemy import select
"""
SEED = COMMON + """
sender = ContentFakeEmailSender()
app.dependency_overrides[get_email_sender] = lambda: sender
with TestClient(app) as c:
    for slug in ("visible", "waiting"):
        account = _project(c, sender, slug=slug, title=slug.title())
        settings.scan_mode = "async" if slug == "waiting" else "sync"
        assert _upload_asset(c, account, slug, slug+".stl", _stl()).status_code == 201
        if slug == "visible":
            _publish_public_project(c, account, slug)
        c.cookies.clear()
"""
VERIFY = COMMON + """
with TestClient(app) as c, SessionLocal() as db:
    approved, pending = db.scalars(select(ProjectAsset).order_by(ProjectAsset.id)).all()
    assert approved.scan_state == "clean" and pending.scan_state == "pending"
    assert c.get("/api/projects/visible").status_code == 200
    assert c.get(f"/api/assets/{approved.id}/download").content == _stl()
    assert c.get(f"/api/assets/{pending.id}/download").status_code == 404
    with get_asset_storage().open(pending.storage_key, quarantine=True) as f:
        assert f.read() == _stl()
    print("Restored approved bytes, quarantine bytes and public visibility verified")
"""

if __name__ == "__main__":
    drill()
