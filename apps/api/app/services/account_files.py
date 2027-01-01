"""Private file inventory and verified ZIP export for the current owner."""
import hashlib
import json
import re
import shutil
from tempfile import TemporaryFile
from zipfile import ZipFile

from sqlalchemy import select

from app.db.models import Model, ModelFile, Project, ProjectAsset
from app.services.storage import get_asset_storage


def inventory(db, uid):
    for entity, file in ((Model, ModelFile), (Project, ProjectAsset)):
        yield from db.execute(select(entity.slug, file).join(file).where(entity.owner_user_id == uid))


def build_archive(db, uid, metadata):
    storage = get_asset_storage()
    archive = TemporaryFile()
    entries = []
    try:
        with ZipFile(archive, "w") as result:
            for slug, row in inventory(db, uid):
                model = isinstance(row, ModelFile)
                name = row.filename if model else row.original_filename
                digest = row.checksum if model else row.sha256
                size = row.size if model else row.size_bytes
                group = "models" if model else "projects"
                entry = dict(group=group, slug=slug, filename=name,
                             archived=not row.is_current if model else row.archived)
                entries.append(entry)
                if row.scan_state != "clean" or row.storage_root != "approved" or not row.storage_key:
                    entry["excluded"] = "not_approved"
                    continue
                with TemporaryFile() as verified:
                    sha = hashlib.sha256()
                    try:
                        with storage.open(row.storage_key) as source:
                            while chunk := source.read(256 * 1024):
                                if verified.tell() + len(chunk) > size:
                                    raise ValueError("Size mismatch")
                                verified.write(chunk)
                                sha.update(chunk)
                    except (FileNotFoundError, ValueError):
                        entry["excluded"] = "unavailable"
                        continue
                    if verified.tell() != size or sha.hexdigest() != digest:
                        entry["excluded"] = "integrity"
                        continue
                    verified.seek(0)
                    ext = row.format if re.fullmatch("[a-z0-9_]{1,12}", row.format) else "bin"
                    path = f"{group}/{row.id}.{ext}"
                    with result.open(path, "w", force_zip64=True) as output:
                        shutil.copyfileobj(verified, output)
                    entry.update(path=path, sha256=digest, bytes=size)
            result.writestr("account.json", json.dumps(dict(metadata, files=entries), ensure_ascii=False))
        archive.seek(0)
        return archive
    except BaseException:
        archive.close()
        raise
