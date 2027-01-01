"""Search a bounded page of public release BOMs without a stale secondary index."""
from sqlalchemy import func, select

from app.db.models import License, Project, ProjectRelease
from app.services.content import _all_project_assets_clean_condition, _forkable


def search_components(db, query, offset):
    latest = (select(func.max(ProjectRelease.number))
              .where(ProjectRelease.project_id == Project.id)
              .correlate(Project).scalar_subquery())
    stmt = (select(Project, ProjectRelease)
            .join(License, License.id == Project.license_id)
            .join(ProjectRelease, ProjectRelease.project_id == Project.id)
            .where(ProjectRelease.number == latest, Project.status == "published",
                   Project.visibility == "public", Project.hardware["revision"].as_string().is_not(None),
                   License.name.in_(("CC0 1.0", "CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0")),
                   _all_project_assets_clean_condition())
            .order_by(Project.id).offset(offset).limit(21))
    rows = db.execute(stmt).all()
    items = []
    for project, release in rows[:20]:
        board = release.snapshot.get("hardware")
        if not board or board != project.hardware or not _forkable(project, release):
            continue
        for part in board["parts"]:
            if any(query.casefold() in part.get(key, "").casefold()
                   for key in ("part", "manufacturer", "description", "specs", "substitute")):
                items.append(dict(slug=project.slug, title=project.title, version=release.number,
                                  creator=release.snapshot["creator"]["display_name"],
                                  license=release.snapshot["license"]["name"],
                                  revision=board["revision"], part=part["part"],
                                  manufacturer=part["manufacturer"], references=part["references"],
                                  dnp=part["dnp"]))
    return {"items": items, "more": len(rows) > 20}
