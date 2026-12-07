"""Database connectivity and seed-data tests."""
from sqlalchemy import text

from app.db.models import Author, Category, License, Model
from app.db.session import SessionLocal, engine


def test_database_connection():
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar() == 1


def test_seed_counts():
    with SessionLocal() as db:
        assert db.query(Author).count() == 5
        assert db.query(Category).count() == 6
        assert db.query(License).count() == 5
        assert db.query(Model).count() == 4


def test_seed_includes_proprietary_author_for_smart_lock():
    with SessionLocal() as db:
        model = db.query(Model).filter(Model.slug == "smart-lock").one()
        author = db.query(Author).filter(Author.id == model.author_id).one()
        assert author.display_name == "Proprietary"


def test_seed_model_categories_and_licenses_resolve():
    with SessionLocal() as db:
        for model in db.query(Model).all():
            assert model.category is not None
            assert model.author is not None
            assert model.license is not None