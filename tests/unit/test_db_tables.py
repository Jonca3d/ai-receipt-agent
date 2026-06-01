from sqlalchemy import inspect
from sqlmodel import SQLModel, create_engine

from receiptflow.db import models as _models  # noqa: F401


def test_create_db_and_tables_creates_all_tables():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    table_names = set(inspect(engine).get_table_names())
    expected = {
        "users",
        "input_messages",
        "receipts",
        "receipt_items",
        "known_abbreviations",
        "hitl_sessions",
        "llm_interactions",
    }
    assert expected.issubset(table_names)
