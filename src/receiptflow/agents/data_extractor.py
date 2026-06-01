import json
from decimal import Decimal

from receiptflow.agents._prompts import merge_prompt_tracking
from receiptflow.agents._text import get_receipt_text
from receiptflow.graph.state import ReceiptState
from receiptflow.llm.llm_response_schemas import ItemsExtractionResponse
from receiptflow.llm.runner import get_llm_client, get_model_for_task, use_mock_llm


def _item_to_dict(item) -> dict:
    return {
        "name": item.name,
        "quantity": str(Decimal(str(item.quantity))),
        "unit": item.unit or "шт",
        "price_per_unit": str(Decimal(str(item.price_per_unit)).quantize(Decimal("0.01")))
        if item.price_per_unit is not None
        else None,
        "total_price": str(Decimal(str(item.total_price)).quantize(Decimal("0.01"))),
        "raw_line": item.raw_line,
    }


def extract_items_json(state: ReceiptState) -> dict:
    text = get_receipt_text(state)
    attempts = state.get("extraction_attempts", 0)

    if not text:
        return {"extracted_json": [], "extraction_attempts": attempts + 1}

    if use_mock_llm():
        mock_items = [
            {
                "name": "Mock Item 1",
                "quantity": "1",
                "unit": "шт",
                "price_per_unit": "50.00",
                "total_price": "50.00",
                "raw_line": "Mock Item 1 50.00",
            },
            {
                "name": "Mock Item 2",
                "quantity": "2",
                "unit": "шт",
                "price_per_unit": "25.00",
                "total_price": "50.00",
                "raw_line": "Mock Item 2 2x25.00 50.00",
            },
        ]
        return {"extracted_json": mock_items, "extraction_attempts": attempts + 1}

    client = get_llm_client()
    validation_errors = state.get("validation_errors", [])
    prompt = client.render_prompt("extract_items.jinja2", ocr_text=text)
    if validation_errors:
        prompt += (
            "\n\nПредыдущий ответ не прошёл валидацию. Исправь ошибки:\n"
            + "\n".join(validation_errors)
        )

    model = get_model_for_task("extract_items")
    result = client.generate_structured_sync(
        model, prompt, ItemsExtractionResponse, temperature=0.0, think=False
    )

    return {
        "extracted_json": [_item_to_dict(i) for i in result.items],
        "extraction_attempts": attempts + 1,
        **merge_prompt_tracking(state, "extract_items", prompt, model),
    }
