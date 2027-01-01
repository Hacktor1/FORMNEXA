"""Private bookmarks and opt-in public collections of currently visible items."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_session, require_csrf_session, _rate_limit
from app.core.ids import next_id
from app.db.models import (AuthSession, Collection, CollectionAccess as Access,
                           CollectionModel, CollectionProject, Model, Project)
from app.db.session import get_db
from app.services.content import get_creator_for_user, get_public_creator, _all_project_assets_clean_condition
from app.services.model_lifecycle import _all_model_files_clean_condition

router = APIRouter(prefix="/collections", tags=["collections"])


class Title(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1, max_length=90, pattern=r"^[^\x00\r\n]*$")


class Visibility(BaseModel):
    model_config = ConfigDict(extra="forbid")
    public: bool


def owned(db, session, cid):
    access = db.scalar(select(Access).filter_by(collection_id=cid, owner_id=session.user.id))
    if not access:
        raise HTTPException(404, "Collection unavailable")
    return access


def sources():
    return {
        "model": (Model, CollectionModel, CollectionModel.model_id, _all_model_files_clean_condition()),
        "project": (Project, CollectionProject, CollectionProject.project_id, _all_project_assets_clean_condition()),
    }


def listing(db, uid, public_only):
    stmt = select(Collection, Access).join(Access).where(Access.owner_id == uid)
    if public_only:
        stmt = stmt.where(Access.public.is_(True))
    lists = {row.id: dict(id=row.id, title=row.title, public=a.public, items=[])
             for row, a in db.execute(stmt.order_by(Collection.id.desc()))}
    if lists:
        for kind, (entity, link, fk, clean) in sources().items():
            items = select(link.collection_id, entity.slug, entity.title).join(
                entity, fk == entity.id).where(link.collection_id.in_(lists.keys()),
                entity.visibility == "public", entity.status == "published", clean).order_by(entity.title)
            for cid, slug, title in db.execute(items):
                lists[cid]["items"].append(dict(kind=kind, slug=slug, title=title))
    return list(lists.values())


@router.get("/me")
def mine(db: Session = Depends(get_db), session: AuthSession = Depends(get_current_session)):
    return listing(db, session.user.id, False)


@router.get("/creator/{slug}")
def public_lists(slug: str, db: Session = Depends(get_db)):
    author = get_public_creator(db, slug)
    if not author or not author.user_id:
        raise HTTPException(404, "Creator unavailable")
    return listing(db, author.user_id, True)


@router.post("", status_code=201)
def create(payload: Title, db: Session = Depends(get_db), session: AuthSession = Depends(require_csrf_session)):
    uid = session.user.id
    _rate_limit([(f"collections:{uid}", 20, 60)])
    cid = next_id(db, "collections")
    if db.scalar(select(func.count()).select_from(Access).where(Access.owner_id == uid)) >= 30:
        raise HTTPException(409, "Collection limit")
    db.add(Collection(id=cid, title=payload.title))
    db.flush()
    db.add(Access(collection_id=cid, owner_id=uid, public=False))
    db.commit()
    return {"id": cid}


@router.patch("/{cid}")
def change(cid: int, payload: Visibility, db: Session = Depends(get_db),
           session: AuthSession = Depends(require_csrf_session)):
    row = owned(db, session, cid)
    if payload.public and not get_creator_for_user(db, session.user.id):
        raise HTTPException(403, "Creator profile required")
    row.public = payload.public
    db.commit()
    return {"public": row.public}


@router.delete("/{cid}", status_code=204)
def remove(cid: int, db: Session = Depends(get_db), session: AuthSession = Depends(require_csrf_session)):
    row = owned(db, session, cid)
    db.execute(delete(CollectionProject).where(CollectionProject.collection_id == cid))
    db.delete(row)
    db.flush()
    db.delete(db.get(Collection, cid))
    db.commit()


@router.post("/{cid}/{kind}/{slug}")
def toggle(cid: int, kind: Literal["model", "project"], slug: str, saved: bool,
           db: Session = Depends(get_db), session: AuthSession = Depends(require_csrf_session)):
    owned(db, session, cid)
    _rate_limit([(f"saved:{session.user.id}", 60, 60)])
    entity, link, fk, clean = sources()[kind]
    item = db.scalar(select(entity.id).where(entity.slug == slug, entity.visibility == "public",
                                              entity.status == "published", clean))
    if item is None:
        raise HTTPException(404, "Item unavailable")
    key = (cid, item)
    row = db.get(link, key)
    if saved and not row:
        db.scalar(select(Collection.id).where(Collection.id == cid).with_for_update())
        if db.scalar(select(func.count()).select_from(link).where(link.collection_id == cid)) >= 100:
            raise HTTPException(409, "Item limit")
        db.add(link(collection_id=cid, **{fk.key: item}))
    elif row and not saved:
        db.delete(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if not saved or not db.get(link, key):
            raise HTTPException(409, "Item changed")
    return {"saved": saved}
