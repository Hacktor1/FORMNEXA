"""Public guide discovery. Keep working copies and file records out of results."""
from sqlalchemy import func, select

from app.db.models import Project, ProjectRelease
from app.services.content import _all_project_assets_clean_condition


def public_guides(db, q, level, offset):
    latest = (select(func.max(ProjectRelease.number))
              .where(ProjectRelease.project_id == Project.id).correlate(Project).scalar_subquery())
    stmt = (select(Project.slug, Project.guide, Project.release_notices,
                   ProjectRelease.number, ProjectRelease.snapshot)
            .join(ProjectRelease, ProjectRelease.project_id == Project.id)
            .where(Project.status == "published", Project.visibility == "public",
                   ProjectRelease.number == latest, _all_project_assets_clean_condition(),
                   Project.guide["level"].as_string().is_not(None)))
    if level:
        stmt = stmt.where(Project.guide["level"].as_string() == level)
    if q.strip():
        stmt = stmt.where(Project.title.icontains(q.strip(), autoescape=True))
    rows = db.execute(stmt.order_by(ProjectRelease.snapshot["released_at"].as_string().desc(),
                                    Project.id.desc()).offset(offset).limit(13)).all()
    items = []
    for slug, current, notices, number, snapshot in rows[:12]:
        if (notices or {}).get(str(number), {}).get("deprecated"):
            continue
        guide = snapshot.get("guide")
        if not guide or guide != current:
            continue
        steps = guide["steps"]
        tools = list(dict.fromkeys(step["tools"] for step in steps if step.get("tools")))
        items.append(dict(slug=slug, title=snapshot["title"], version=number,
                          creator=snapshot["creator"]["display_name"], level=guide["level"],
                          minutes=sum(step["minutes"] for step in steps), steps=len(steps),
                          tools=tools, safety=any(step.get("safety") for step in steps),
                          revision=guide.get("revision", ""),
                          mismatch=bool(guide.get("revision") and guide["revision"] !=
                                        (snapshot.get("hardware") or {}).get("revision"))))
    return {"items": items, "more": len(rows) > 12}
