from datetime import UTC, datetime

from receiptflow.services.persist_service import persist_confirmed_receipt


def test_persist_confirmed_receipt_saves_to_db(in_memory_db):
    state = {
        "is_receipt": True,
        "user_confirmed": True,
        "input_data": {
            "user_id": "test_user",
            "source": "cli",
            "received_at": datetime.now(UTC),
            "input_type": "text",
        },
        "input_type": "text",
        "store_name": "Store",
        "receipt_total_amount": "100.00",
        "items_total_amount": "100.00",
        "is_total_matched": True,
        "currency": "RUB",
        "extracted_json": [
            {"name": "Item", "quantity": "1", "total_price": "100.00", "category": "Прочее"}
        ],
        "items_with_categories": [
            {"name": "Item", "quantity": "1", "total_price": "100.00", "category": "Прочее"}
        ],
    }

    ids = persist_confirmed_receipt(state)
    assert "receipt_id" in ids
    assert "pattern_id" not in ids
