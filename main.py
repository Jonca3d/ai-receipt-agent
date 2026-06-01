import argparse
import asyncio
import sys
import uuid
from datetime import UTC, datetime

from receiptflow.cli.confirm import ask_final_confirmation, display_final_summary
from receiptflow.cli.hitl import run_graph_with_hitl
from receiptflow.config import settings
from receiptflow.graph.state import ReceiptState
from receiptflow.graph.workflow import create_workflow
from receiptflow.llm.runner import get_llm_client
from receiptflow.services.health_service import check_postgres, check_qdrant
from receiptflow.services.persist_service import persist_confirmed_receipt


async def run_cli(image_path: str | None, text: str | None, debug: bool) -> None:
    settings.cli_debug = debug
    if debug:
        from receiptflow.utils.terminal_ui import init_terminal

        init_terminal()

    print(f"Запуск в режиме: {settings.app_mode}")
    print(f"БД: {settings.database_url}")
    print(f"Qdrant: {settings.qdrant_url if settings.uses_qdrant else '(не настроен)'}")
    print(f"LLM provider: {settings.llm_provider}")
    if settings.uses_openrouter:
        print(f"OpenRouter: {settings.openrouter_base_url}")
    else:
        print(f"Ollama: {settings.ollama_base_url}")
    if debug:
        print("Отладка CLI: включена (вывод состояния узлов и LLM in/out)")

    pg_ok, pg_msg = check_postgres()
    if pg_ok:
        print(f"PostgreSQL/SQLite: OK ({pg_msg})")
    else:
        print(f"Ошибка БД: {pg_msg}")
        sys.exit(1)

    if settings.uses_sqlite:
        from receiptflow.db.database import create_db_and_tables

        create_db_and_tables()

    qdrant_ok, qdrant_msg = check_qdrant()
    if settings.uses_qdrant:
        if qdrant_ok:
            print(f"Qdrant: OK ({qdrant_msg})")
            print(
                f"Embeddings (Ollama): {settings.ollama_base_url}, модель {settings.embedding_model}"
            )
        else:
            print(f"Предупреждение: Qdrant недоступен ({qdrant_msg}). Паттерны не будут сохранены.")

    client = get_llm_client()
    if not client.is_available():
        if settings.uses_openrouter:
            print(
                "Ошибка: OpenRouter недоступен. Задайте OPENROUTER_API_KEY в .env "
                "(см. https://openrouter.ai/keys)."
            )
        else:
            print(
                "Ошибка: Ollama недоступна. Запустите `ollama serve` и загрузите модель "
                "(см. config/models.yaml)."
            )
        sys.exit(1)

    from receiptflow.llm.model_registry import get_model_registry

    registry = get_model_registry()
    available = registry.list_available_models()
    if not available and not settings.uses_openrouter:
        print("Ошибка: в Ollama нет загруженных моделей. Выполните `ollama pull gemma4:e4b`.")
        sys.exit(1)
    for task in ("classify_receipt", "extract_metadata", "extract_items", "assign_categories"):
        req_name = registry.get_requested_model_for_task(task)
        resolved = registry.get_model_for_task(task)
        if resolved != req_name:
            print(f"Модель для {task}: {req_name} → {resolved} (fallback)")
        else:
            print(f"Модель для {task}: {resolved}")

    workflow = create_workflow()

    input_data: dict = {
        "source": "cli",
        "user_id": "cli_user",
        "received_at": datetime.now(UTC),
    }

    if image_path:
        input_data["input_type"] = "image"
        input_data["content_uri"] = image_path
        print(f"Обработка изображения: {image_path}")
    elif text:
        input_data["input_type"] = "text"
        input_data["content"] = text
        print(f"Обработка текста:\n{text}")
    else:
        print("Ошибка: укажите --image или --text")
        sys.exit(1)

    initial_state = ReceiptState(
        input_data=input_data,
        raw_text=text if text else None,
        source_file_uri=image_path if image_path else None,
        extraction_attempts=0,
        currency="RUB",
        successful_prompts={},
        llm_models_used={},
    )

    print(f"Запуск графа обработки ({settings.llm_provider})...")
    thread_id = f"cli-{uuid.uuid4()}"
    result = run_graph_with_hitl(workflow, initial_state, thread_id)

    if result.get("user_rejected"):
        print("\nОбработка отменена пользователем.")
        return

    if not result.get("is_receipt"):
        display_final_summary(result)
        return

    display_final_summary(result)
    if ask_final_confirmation():
        result["user_confirmed"] = True
        ids = persist_confirmed_receipt(result)
        print(f"\nСохранено в БД: receipt_id={ids['receipt_id']}")
        if ids.get("pattern_id"):
            print(f"Паттерн сохранён в Qdrant: pattern_id={ids['pattern_id']}")
        elif settings.uses_qdrant and not qdrant_ok:
            print("Qdrant недоступен — паттерн не сохранён.")
    else:
        print("\nСохранение отменено.")


def main() -> None:
    parser = argparse.ArgumentParser(description="ReceiptFlow AI CLI")
    parser.add_argument("--image", type=str, help="Путь к изображению чека")
    parser.add_argument("--text", type=str, help="Текст чека")
    parser.add_argument("--debug", action="store_true", help="Отладочный вывод узлов и LLM")
    parser.add_argument("--api", action="store_true", help="Запустить FastAPI сервер")

    args = parser.parse_args()

    if args.api:
        import uvicorn

        uvicorn.run("receiptflow.api.app:app", host="0.0.0.0", port=8000, reload=True)
    else:
        asyncio.run(run_cli(args.image, args.text, args.debug))


if __name__ == "__main__":
    main()
