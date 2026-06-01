import argparse
import asyncio
import sys
from datetime import UTC, datetime

from receiptflow.config import settings
from receiptflow.db.database import create_db_and_tables
from receiptflow.graph.state import ReceiptState
from receiptflow.graph.workflow import create_workflow
from receiptflow.llm.runner import get_llm_client


async def run_cli(image_path: str | None, text: str | None, debug: bool) -> None:
    settings.cli_debug = debug
    if debug:
        from receiptflow.utils.terminal_ui import init_terminal

        init_terminal()

    print(f"Запуск в режиме: {settings.app_mode}")
    print(f"БД: {settings.database_url}")
    print(f"Ollama: {settings.ollama_base_url}")
    if debug:
        print("Отладка CLI: включена (вывод состояния узлов и LLM in/out)")

    client = get_llm_client()
    if not client.is_available():
        print(
            "Ошибка: Ollama недоступна. Запустите `ollama serve` и загрузите модель "
            "(см. config/models.yaml)."
        )
        sys.exit(1)

    from receiptflow.llm.model_registry import get_model_registry

    registry = get_model_registry()
    available = registry.list_available_models()
    if not available:
        print("Ошибка: в Ollama нет загруженных моделей. Выполните `ollama pull gemma4:e4b`.")
        sys.exit(1)
    for task in ("classify_receipt", "extract_metadata", "extract_items", "assign_categories"):
        req_name = registry.get_requested_model_for_task(task)
        resolved = registry.get_model_for_task(task)
        if resolved != req_name:
            print(f"Модель для {task}: {req_name} → {resolved} (fallback)")
        else:
            print(f"Модель для {task}: {resolved}")

    if settings.database_url.startswith("sqlite"):
        print("Инициализация SQLite БД...")
        create_db_and_tables()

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
    )

    print("Запуск графа обработки (локальная LLM)...")
    result = workflow.invoke(initial_state)

    print("\n=== Результат обработки ===")
    if result.get("is_receipt"):
        print(f"Магазин: {result.get('store_name') or '—'}")
        print(f"Дата: {result.get('receipt_datetime') or '—'}")
        print(
            f"Итог чека: {result.get('receipt_total_amount')} "
            f"{result.get('currency', 'RUB')}"
        )
        if result.get("items_total_amount") is not None:
            print(f"Сумма позиций: {result.get('items_total_amount')}")
            matched = result.get("is_total_matched")
            print(f"Сверка итога: {'совпадает' if matched else 'не совпадает'}")

        items = result.get("items_with_categories") or result.get("extracted_json", [])
        if items:
            print("\nПозиции:")
            for i, item in enumerate(items, 1):
                category = item.get("category", "—")
                print(
                    f"{i}. {item.get('name')} — {item.get('total_price')} "
                    f"{result.get('currency', 'RUB')} — {category}"
                )

        if result.get("receipt_id"):
            db_path = settings.database_url.replace("sqlite:///", "")
            print(f"\nСохранено в БД: receipt_id={result.get('receipt_id')}, файл={db_path}")

        if result.get("is_total_matched") is False:
            print("\nВНИМАНИЕ: Сумма позиций не совпадает с итогом чека!")
            for warning in result.get("total_reconciliation_warnings", []):
                print(f"- {warning}")
    else:
        print("Текст не распознан как чек.")
        for warning in result.get("warnings", []):
            print(f"- {warning}")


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
