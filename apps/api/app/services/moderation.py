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


def queue(db, status="open", kind=None, reason=None, after=0):
    query = select(ContentReport).where(ContentReport.id > after, ContentReport.status == status)
    if kind:
        query = query.where(ContentReport.kind == kind)
    if reason:
        query = query.where(ContentReport.reason == reason)
    for row in db.scalars(query.order_by(ContentReport.id).limit(100)):
        item = {key: getattr(row, key) for key in ("id", "kind", "slug", "reason", "details",
                "status", "created_at", "reviewed_at", "reviewer")}
        if row.kind == "comment" and status == "open":
            comment = db.get(ProjectComment, row.target_id)
            if comment and not comment.hidden and comment.created_at <= row.created_at:
                item["comment"] = comment.body
        yield item


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "dismissed", "unpublished"])
    parser.add_argument("--id", type=int)
    parser.add_argument("--kind", choices=["model", "project", "comment"])
    parser.add_argument("--reason", choices=["spam", "rights", "unsafe", "other"])
    parser.add_argument("--after", type=int, default=0)
    parser.add_argument("--status", choices=["open", "dismissed", "unpublished"], default="open")
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        if args.action == "list":
            for item in queue(db, args.status, args.kind, args.reason, args.after):
                print(json.dumps(item, default=str))
        elif args.id:
            resolve(db, args.id, args.action, getpass.getuser())
        else:
            parser.error("--id required for decisions")


if __name__ == "__main__":
    main()
