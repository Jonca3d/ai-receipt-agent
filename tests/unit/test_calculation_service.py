import pytest
from decimal import Decimal
from receiptflow.interfaces.schemas import ReceiptItem
from receiptflow.services.calculation_service import CalculationService

def test_sum_items():
    service = CalculationService()
    items = [
        ReceiptItem(name="Item 1", total_price=Decimal("10.50")),
        ReceiptItem(name="Item 2", total_price=Decimal("20.00")),
    ]
    assert service.sum_items(items) == Decimal("30.50")

def test_reconcile_total_match():
    service = CalculationService()
    items = [
        ReceiptItem(name="Item 1", total_price=Decimal("10.50")),
        ReceiptItem(name="Item 2", total_price=Decimal("20.00")),
    ]
    result = service.reconcile_total(items, Decimal("30.50"))
    assert result.is_total_matched is True
    assert result.difference_amount == Decimal("0.00")

def test_reconcile_total_mismatch():
    service = CalculationService()
    items = [
        ReceiptItem(name="Item 1", total_price=Decimal("10.50")),
        ReceiptItem(name="Item 2", total_price=Decimal("20.00")),
    ]
    result = service.reconcile_total(items, Decimal("35.00"))
    assert result.is_total_matched is False
    assert result.difference_amount == Decimal("4.50")
