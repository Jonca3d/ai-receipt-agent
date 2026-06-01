from receiptflow.graph.state import ReceiptState
from receiptflow.services.db_service import save_receipt_from_state


def save_to_db(state: ReceiptState) -> dict:
    """Узел оставлен для совместимости; сохранение выполняется через persist_service после HITL."""
    if not state.get("is_receipt"):
        return {}
    if not state.get("user_confirmed"):
        return {}
    if state.get("needs_user_input"):
        return {"warnings": ["Сохранение пропущено: требуется подтверждение пользователя (HITL)."]}

    ids = save_receipt_from_state(dict(state))
    return {
        "receipt_id": ids["receipt_id"],
        "input_message_id": ids["input_message_id"],
        "session_id": ids.get("user_id"),
    }
