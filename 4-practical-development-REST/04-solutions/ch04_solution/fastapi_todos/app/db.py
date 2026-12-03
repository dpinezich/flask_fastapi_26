"""Database wiring — engine, Base, session dependency."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# The only difference from the example: the tests point TODOS_DATABASE_URL at
# their own file so they don't write to ./todos.db.
DATABASE_URL = os.getenv("TODOS_DATABASE_URL", "sqlite:///./todos.db")

# SQLAlchemy 2 sets check_same_thread=False for SQLite files itself
engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
