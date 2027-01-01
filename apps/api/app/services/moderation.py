"""Operator-only CLI. No public read, admin HTTP route or automatic takedown."""
import argparse
import getpass
import json
from datetime import datetime, timezone

from sqlalchemy import select, update

from app.db.models import ContentReport, Model, Project, ProjectComment
from app.db.session import SessionLocal


def resolve(db, report_id, action, reviewer):
    if action not in ("dismissed", "unpublished"):
        raise ValueError("Invalid action")
    now = datetime.now(timezone.utc)
    changed = db.execute(update(ContentReport).where(
        ContentReport.id == report_id, ContentReport.status == "open"
    ).values(status=action, reviewed_at=now, reviewer=reviewer))
    if changed.rowcount != 1:
        raise ValueError("No open report")
    if action == "unpublished":
        report = db.get(ContentReport, report_id)
        if report.kind == "comment":
            changed = db.execute(update(ProjectComment).where(
                ProjectComment.id == report.target_id, ProjectComment.hidden.is_(False),
                ProjectComment.created_at <= report.created_at,
            ).values(hidden=True))
            if changed.rowcount != 1:
                raise ValueError("Comment changed or unavailable")
            return
        target = Model if report.kind == "model" else Project
        changed = db.execute(update(target).where(
            target.id == report.target_id, target.slug == report.slug,
            target.status == "published", target.created_at <= report.created_at,
        ).values(status="draft", visibility="private", updated_at=now))
        if changed.rowcount != 1:
            raise ValueError("Target changed or no longer published")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "dismissed", "unpublished"])
    parser.add_argument("--id", type=int)
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        if args.action == "list":
            for row in db.scalars(select(ContentReport).where(
                ContentReport.status == "open"
            ).order_by(ContentReport.id).limit(100)):
                item = {key: getattr(row, key) for key in ("id", "kind", "slug", "reason", "details")}
                if row.kind == "comment":
                    comment = db.get(ProjectComment, row.target_id)
                    item["comment"] = comment.body if comment else None
                print(json.dumps(item))
        elif args.id:
            resolve(db, args.id, args.action, getpass.getuser())
        else:
            parser.error("--id required for decisions")


if __name__ == "__main__":
    main()
