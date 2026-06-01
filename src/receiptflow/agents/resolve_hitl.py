from datetime import UTC, datetime
import uuid
from typing import Any

from sqlmodel import Session

from receiptflow.db.database import engine
from receiptflow.db.models import HitlSession
from receiptflow.graph.state import ReceiptState


def _build_proposed_payload(state: ReceiptState) -> dict[str, Any]:
    stage = state.get("hitl_stage")
    items = state.get("items_with_categories") or state.get("extracted_json") or []
    if stage == "reconcile":
        items = state.get("extracted_json") or []
    return {
        "hitl_stage": stage,
        "store_name": state.get("store_name"),
        "receipt_total_amount": state.get("receipt_total_amount"),
        "items": items,
        "warnings": state.get("total_reconciliation_warnings") or state.get("warnings") or [],
    }


def _save_hitl_session(state: ReceiptState, status: str, resolved_payload: dict | None = None) -> str:
    session_id = state.get("hitl_session_id")
    stage = state.get("hitl_stage") or "unknown"
    reason = state.get("hitl_reason") or "Требуется подтверждение пользователя"
    question = f"[{stage}] Подтвердите результат: {reason}"
    proposed = _build_proposed_payload(state)

    with Session(engine) as session:
        if session_id:
            hitl = session.get(HitlSession, uuid.UUID(session_id))
            if hitl:
                hitl.status = status
                hitl.resolved_payload = resolved_payload
                hitl.resolved_at = datetime.now(UTC)
                session.add(hitl)
                session.commit()
                return str(hitl.id)

        hitl = HitlSession(
            reason=reason,
            question=question,
            proposed_payload=proposed,
            status=status,
            resolved_payload=resolved_payload,
            resolved_at=datetime.now(UTC) if status == "resolved" else None,
        )
        session.add(hitl)
        session.commit()
        return str(hitl.id)


def resolve_hitl(state: ReceiptState) -> dict:
    if state.get("user_rejected"):
        _save_hitl_session(state, "rejected")
        return {"needs_user_input": False, "user_confirmed": False}

    stage = state.get("hitl_stage")
    action = state.get("hitl_action", "accept")
    resolved_payload = state.get("resolved_payload") or _build_proposed_payload(state)
    resolved_payload.setdefault("hitl_stage", stage)

    if resolved_payload.get("receipt_total_amount"):
        resolved_payload_amount = resolved_payload["receipt_total_amount"]
    else:
        resolved_payload_amount = state.get("receipt_total_amount")

    items = resolved_payload.get("items") or state.get("items_with_categories") or state.get(
        "extracted_json", []
    )

    updates: dict[str, Any] = {
        "needs_user_input": False,
        "extracted_json": items,
        "resolved_payload": resolved_payload,
        "hitl_session_id": _save_hitl_session(state, "resolved", resolved_payload),
    }

    if stage == "categories":
        updates["items_with_categories"] = items
    elif stage == "reconcile" and action == "accept":
        updates["reconcile_override"] = True

    if resolved_payload_amount is not None:
        updates["receipt_total_amount"] = str(resolved_payload_amount)

    if resolved_payload.get("store_name"):
        updates["store_name"] = resolved_payload["store_name"]

    return updates
