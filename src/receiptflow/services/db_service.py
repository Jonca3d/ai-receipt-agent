import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlmodel import Session, select

from receiptflow.db.database import engine
from receiptflow.db.models import InputMessage, Receipt, ReceiptItemModel, User


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _to_decimal(value: str | float | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def save_receipt_from_state(state: dict[str, Any]) -> dict[str, str]:
    input_data = state.get("input_data") or {}
    user_external_id = str(input_data.get("user_id", "cli_user"))
    source = str(input_data.get("source", "cli"))
    received_at = input_data.get("received_at")
    if isinstance(received_at, str):
        received_at = _parse_datetime(received_at)
    if received_at is None:
        received_at = datetime.now(UTC)

    items = state.get("items_with_categories") or state.get("extracted_json") or []
    warnings = list(state.get("warnings") or [])
    warnings.extend(state.get("total_reconciliation_warnings") or [])

    with Session(engine) as session:
        user = session.exec(
            select(User).where(
                User.external_user_id == user_external_id,
                User.source == source,
            )
        ).first()
        if user is None:
            user = User(external_user_id=user_external_id, source=source)
            session.add(user)
            session.flush()

        input_message = InputMessage(
            user_id=user.id,
            source=source,
            source_message_id=input_data.get("message_id"),
            input_type=str(state.get("input_type") or input_data.get("input_type", "unknown")),
            content_uri=state.get("source_file_uri") or input_data.get("content_uri"),
            received_at=received_at,
        )
        session.add(input_message)
        session.flush()

        receipt = Receipt(
            user_id=user.id,
            input_message_id=input_message.id,
            store_name=state.get("store_name"),
            receipt_datetime=_parse_datetime(state.get("receipt_datetime")),
            receipt_date_source=state.get("receipt_date_source") or "unknown",
            currency=state.get("currency") or "RUB",
            receipt_total_amount=_to_decimal(state.get("receipt_total_amount")),
            items_total_amount=_to_decimal(state.get("items_total_amount")),
            difference_amount=_to_decimal(state.get("total_difference_amount")),
            is_total_matched=state.get("is_total_matched"),
            source_file_uri=state.get("source_file_uri"),
            raw_text=state.get("raw_text"),
            ocr_text=state.get("ocr_text"),
            status="processed",
            warnings=warnings,
        )
        session.add(receipt)
        session.flush()

        for item in items:
            session.add(
                ReceiptItemModel(
                    receipt_id=receipt.id,
                    raw_name=str(item.get("name", "")),
                    normalized_name=item.get("normalized_name"),
                    quantity=_to_decimal(item.get("quantity")) or Decimal("1"),
                    unit=item.get("unit"),
                    price_per_unit=_to_decimal(item.get("price_per_unit")),
                    total_price=_to_decimal(item.get("total_price")) or Decimal("0"),
                    category_name=item.get("category"),
                    category_confidence=_to_decimal(item.get("category_confidence")),
                    normalization_confidence=_to_decimal(item.get("normalization_confidence")),
                    raw_line=item.get("raw_line"),
                )
            )

        session.commit()

        return {
            "receipt_id": str(receipt.id),
            "input_message_id": str(input_message.id),
            "user_id": str(user.id),
        }
