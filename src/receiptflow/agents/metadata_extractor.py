from decimal import Decimal

from receiptflow.agents._prompts import merge_prompt_tracking
from receiptflow.agents._text import get_receipt_text
from receiptflow.graph.state import ReceiptState
from receiptflow.llm.llm_response_schemas import ReceiptMetadataResponse
from receiptflow.llm.runner import get_llm_client, get_model_for_task, use_mock_llm


def _format_amount(value: float | str | None) -> str | None:
    if value is None:
        return None
    return str(Decimal(str(value)).quantize(Decimal("0.01")))


def extract_receipt_metadata(state: ReceiptState) -> dict:
    text = get_receipt_text(state)
    if not text:
        return {}

    if use_mock_llm():
        return {
            "store_name": "Mock Store",
            "receipt_datetime": "2026-05-26T12:00:00",
            "receipt_date_source": "llm",
            "receipt_total_amount": "100.00",
            "currency": "RUB",
        }

    client = get_llm_client()
    prompt = client.render_prompt("extract_receipt_meta.jinja2", ocr_text=text)
    model = get_model_for_task("extract_metadata")
    result = client.generate_structured_sync(
        model, prompt, ReceiptMetadataResponse, temperature=0.0
    )

    return {
        "store_name": result.store_name,
        "receipt_datetime": result.receipt_datetime,
        "receipt_date_source": "llm",
        "receipt_total_amount": _format_amount(result.receipt_total_amount),
        "currency": result.currency or "RUB",
        **merge_prompt_tracking(state, "extract_metadata", prompt, model),
    }
