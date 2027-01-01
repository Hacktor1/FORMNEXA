import sqlite3


def test_license_migration_preserves_assignments(alembic_runner, tmp_path):
    path = tmp_path / "license.db"
    def upgrade(version):
        result = alembic_runner("upgrade", version, database_url=f"sqlite:///{path}", cwd="/tmp")
        assert result.returncode == 0, result.stderr
    upgrade("0010_reports")
    with sqlite3.connect(path) as db:
        before = db.execute("SELECT id, name FROM licenses ORDER BY id").fetchall()
        links = db.execute("SELECT id, license_id FROM models ORDER BY id").fetchall()
    upgrade("head")
    with sqlite3.connect(path) as db:
        assert before == db.execute("SELECT id, name FROM licenses ORDER BY id").fetchall()
        assert links == db.execute("SELECT id, license_id FROM models ORDER BY id").fetchall()
        flags = dict(db.execute("SELECT name, commercial_use FROM licenses"))
        assert [flags[x] for x in ("CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0")] == [1, 1, 0]


def test_catalog_and_public_licenses(content_client):
    licenses = {row["name"]: row for row in content_client.get("/api/projects/catalog").json()["licenses"]}
    for name in ("CC BY 4.0", "CC BY-SA 4.0"):
        assert licenses[name]["commercial_use"] is True
    assert licenses["CC BY-NC 4.0"]["commercial_use"] is False
    assert licenses["CC BY-SA 4.0"]["source_url"] == "https://creativecommons.org/licenses/by-sa/4.0/"
    for key in ("commercial_use", "modification_allowed", "attribution_required"):
        assert licenses["Custom"][key] is None
    for row in content_client.get("/api/models").json()["models"]:
        if row["license"]:
            detail = content_client.get("/api/models/" + row["slug"]).json()
            assert row["license"] == detail["license"]
            assert row["license"]["commercial_use"] == licenses[row["license"]["name"]]["commercial_use"]
