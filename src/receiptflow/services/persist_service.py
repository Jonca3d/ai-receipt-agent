"""Сохранение подтверждённого результата в PostgreSQL и Qdrant."""

from typing import Any

from receiptflow.config import settings
from receiptflow.services.db_service import save_receipt_from_state


def persist_confirmed_receipt(state: dict[str, Any]) -> dict[str, str]:
    ids = save_receipt_from_state(state)
    result = {
        "receipt_id": ids["receipt_id"],
        "input_message_id": ids["input_message_id"],
        "user_id": ids.get("user_id", ""),
    }

    if settings.uses_qdrant:
        from receiptflow.services.qdrant_service import save_receipt_pattern

        state_with_id = dict(state)
        state_with_id["receipt_id"] = ids["receipt_id"]
        pattern_id = save_receipt_pattern(state_with_id)
        result["pattern_id"] = pattern_id

    return result
