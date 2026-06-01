from decimal import Decimal

from receiptflow.cli.confirm import _compute_reconciliation


def test_compute_reconciliation_matches_items(capsys):
    state = {
        "is_receipt": True,
        "receipt_total_amount": "973.92",
        "extracted_json": [
            {"name": "A", "total_price": "89.99", "quantity": "1"},
            {"name": "B", "total_price": "883.93", "quantity": "1"},
        ],
        "total_reconciliation_warnings": [
            "Сумма позиций (926.92) не совпадает с итогом чека (973.92). Разница: 47.00"
        ],
    }
    totals = _compute_reconciliation(state)
    assert totals.items_total_amount == Decimal("973.92")
    assert totals.is_total_matched is True
