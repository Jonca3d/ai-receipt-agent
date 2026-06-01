from datetime import UTC, datetime
from decimal import Decimal

from sqlmodel import Session, SQLModel, create_engine, select

from receiptflow.db import models as _models  # noqa: F401
from receiptflow.db.models import Receipt, ReceiptItemModel, User
from receiptflow.services.db_service import save_receipt_from_state


def test_save_receipt_from_state():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    import receiptflow.services.db_service as db_service_module

    original_engine = db_service_module.engine
    db_service_module.engine = engine

    try:
        state = {
            "is_receipt": True,
            "input_data": {
                "user_id": "test_user",
                "source": "cli",
                "received_at": datetime.now(UTC),
                "input_type": "text",
            },
            "input_type": "text",
            "store_name": "Test Store",
            "receipt_datetime": "2026-05-26T12:00:00",
            "receipt_date_source": "llm",
            "receipt_total_amount": "130.00",
            "items_total_amount": "130.00",
            "total_difference_amount": "0.00",
            "is_total_matched": True,
            "currency": "RUB",
            "extracted_json": [
                {
                    "name": "Хлеб",
                    "quantity": "1",
                    "total_price": "50.00",
                    "category": "Продукты",
                },
                {
                    "name": "Молоко",
                    "quantity": "1",
                    "total_price": "80.00",
                    "category": "Продукты",
                },
            ],
        }

        ids = save_receipt_from_state(state)
        assert "receipt_id" in ids

        with Session(engine) as session:
            users = session.exec(select(User)).all()
            receipts = session.exec(select(Receipt)).all()
            items = session.exec(select(ReceiptItemModel)).all()

            assert len(users) == 1
            assert len(receipts) == 1
            assert len(items) == 2
            assert receipts[0].receipt_total_amount == Decimal("130.00")
    finally:
        db_service_module.engine = original_engine
