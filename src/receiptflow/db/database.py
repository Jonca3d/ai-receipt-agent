from sqlmodel import Session, SQLModel, create_engine

from receiptflow.config import settings
from receiptflow.db import models as _models  # noqa: F401 — регистрация таблиц в metadata

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
