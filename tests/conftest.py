import pytest
from sqlmodel import SQLModel, create_engine


@pytest.fixture(autouse=True)
def mock_llm_for_tests(monkeypatch):
    """Интеграционные тесты не требуют запущенной Ollama."""
    monkeypatch.setenv("RECEIPTFLOW_MOCK_LLM", "1")


@pytest.fixture(autouse=True)
def in_memory_db(monkeypatch):
    """In-memory SQLite для тестов сохранения."""
    from receiptflow.db import models as _models  # noqa: F401

    test_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(test_engine)

    import receiptflow.db.database as database_module
    import receiptflow.services.db_service as db_service_module

    monkeypatch.setattr(database_module, "engine", test_engine)
    monkeypatch.setattr(db_service_module, "engine", test_engine)
