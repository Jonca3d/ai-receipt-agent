"""Health-checks для внешних сервисов при старте CLI."""

from sqlalchemy import text

from receiptflow.config import settings
from receiptflow.db.database import create_db_and_tables, engine


def check_postgres() -> tuple[bool, str]:
    if not settings.uses_postgres:
        return True, "SQLite (локальный файл)"

    try:
        create_db_and_tables()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, settings.database_url
    except Exception as exc:
        return False, str(exc)


def check_qdrant() -> tuple[bool, str]:
    if not settings.uses_qdrant:
        return True, "Qdrant не настроен (QDRANT_URL пуст)"

    try:
        from qdrant_client import QdrantClient

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=5,
        )
        client.get_collections()
        return True, settings.qdrant_url
    except Exception as exc:
        return False, str(exc)
