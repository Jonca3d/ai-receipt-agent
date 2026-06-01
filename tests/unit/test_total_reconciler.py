from decimal import Decimal

from receiptflow.agents.total_reconciler import reconcile_total


def test_reconcile_clears_stale_warnings_on_match():
    state = {
        "extracted_json": [
            {"name": "A", "total_price": "10.00", "quantity": "1"},
            {"name": "B", "total_price": "20.00", "quantity": "1"},
        ],
        "receipt_total_amount": "30.00",
        "total_reconciliation_warnings": [
            "Сумма позиций (926.92) не совпадает с итогом чека (973.92). Разница: 47.00"
        ],
    }
    result = reconcile_total(state)
    assert result["is_total_matched"] is True
    assert result["total_reconciliation_warnings"] == []
    assert result["items_total_amount"] == "30.00"


def test_reconcile_adds_warning_on_mismatch():
    state = {
        "extracted_json": [{"name": "A", "total_price": "10.00", "quantity": "1"}],
        "receipt_total_amount": "15.00",
    }
    result = reconcile_total(state)
    assert result["is_total_matched"] is False
    assert len(result["total_reconciliation_warnings"]) == 1
    assert result["needs_user_input"] is True
    assert result["hitl_stage"] == "reconcile"


def test_reconcile_override_skips_hitl_on_mismatch():
    state = {
        "extracted_json": [{"name": "A", "total_price": "10.00", "quantity": "1"}],
        "receipt_total_amount": "15.00",
        "reconcile_override": True,
    }
    result = reconcile_total(state)
    assert result["is_total_matched"] is True
    assert result["total_reconciliation_warnings"] == []
    assert result["needs_user_input"] is False
    assert result["reconcile_override"] is False
