"""Extensions are instantiated at module level and bound in create_app()."""
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base — enables the SQLAlchemy 2.0 style (Mapped[])."""


db = SQLAlchemy(model_class=Base)
