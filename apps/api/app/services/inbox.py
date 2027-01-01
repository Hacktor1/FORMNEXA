from sqlalchemy import select
from app.db.models import CreatorFollow, InboxSettings, Notification


def notify_release(db, project, number):
    if project.visibility != "public" or project.status != "published":
        return
    recipients = select(InboxSettings.user_id).join(
        CreatorFollow, CreatorFollow.user_id == InboxSettings.user_id
    ).where(InboxSettings.releases, CreatorFollow.author_id == project.creator_author_id,
            InboxSettings.user_id != project.owner_user_id)
    db.add_all(Notification(user_id=uid, project_id=project.id, version=number)
               for uid in db.scalars(recipients))


def notify_discussion(db, project, comment, actor, parent):
    recipients = {project.owner_user_id}
    if parent:
        recipients.add(parent.author.user_id)
    recipients.discard(actor)
    for uid in recipients:
        settings = db.get(InboxSettings, uid) if uid else None
        if settings and settings.discussion:
            db.add(Notification(user_id=uid, project_id=project.id, comment_id=comment.id))
