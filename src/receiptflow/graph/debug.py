import json
from collections.abc import Callable
from typing import Any

from receiptflow.config import settings
from receiptflow.graph.state import ReceiptState
from receiptflow.utils.terminal_ui import print_node_header, print_state

_DEBUG_KEYS = (
    "input_type",
    "is_receipt",
    "receipt_detection_confidence",
    "store_name",
    "receipt_datetime",
    "receipt_total_amount",
    "currency",
    "extracted_json",
    "json_valid",
    "validation_errors",
    "extraction_attempts",
    "items_total_amount",
    "is_total_matched",
    "total_difference_amount",
    "needs_user_input",
    "hitl_reason",
    "hitl_stage",
    "hitl_action",
    "resolved_payload",
    "successful_prompts",
    "llm_models_used",
    "pattern_id",
    "items_with_categories",
    "receipt_id",
    "input_message_id",
    "warnings",
)


def _format_payload(data: dict[str, Any] | ReceiptState) -> str:
    subset = {k: data[k] for k in _DEBUG_KEYS if k in data and data[k] is not None}
    if "extracted_json" in subset and isinstance(subset["extracted_json"], list):
        subset["extracted_json"] = f"[{len(subset['extracted_json'])} items]"
    if "items_with_categories" in subset and isinstance(subset["items_with_categories"], list):
        subset["items_with_categories"] = f"[{len(subset['items_with_categories'])} items]"
    return json.dumps(subset, ensure_ascii=False, indent=2, default=str)


def wrap_node(name: str, fn: Callable[[ReceiptState], dict]) -> Callable[[ReceiptState], dict]:
    def wrapped(state: ReceiptState) -> dict:
        if settings.cli_debug:
            print_node_header(name)
            print_state("STATE IN", _format_payload(state))
        result = fn(state)
        if settings.cli_debug:
            print_state("STATE OUT", _format_payload(result))
        return result

    return wrapped
