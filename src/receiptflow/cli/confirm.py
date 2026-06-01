"""Финальное подтверждение результата перед сохранением."""

from decimal import Decimal

from receiptflow.graph.state import ReceiptState
from receiptflow.interfaces.schemas import ReceiptItem
from receiptflow.services.calculation_service import CalculationService


def _items_from_state(state: ReceiptState) -> list[dict]:
    return state.get("items_with_categories") or state.get("extracted_json") or []


def _compute_reconciliation(state: ReceiptState):
    calc = CalculationService()
    items = [
        ReceiptItem(**item_dict)
        for item_dict in _items_from_state(state)
        if item_dict.get("total_price") is not None
    ]
    receipt_total_str = state.get("receipt_total_amount")
    receipt_total = Decimal(receipt_total_str) if receipt_total_str else None
    return calc.reconcile_total(items, receipt_total)


def display_final_summary(state: ReceiptState) -> None:
    print("\n=== Итоговый результат ===")
    if not state.get("is_receipt"):
        print("Текст не распознан как чек.")
        for warning in state.get("warnings") or []:
            print(f"- {warning}")
        return

    print(f"Магазин: {state.get('store_name') or '—'}")
    print(f"Дата: {state.get('receipt_datetime') or '—'}")
    print(f"Итог чека: {state.get('receipt_total_amount') or '—'} {state.get('currency', 'RUB')}")

    totals = _compute_reconciliation(state)
    if totals.items_total_amount is not None:
        print(f"Сумма позиций: {totals.items_total_amount}")
        print(f"Сверка итога: {'совпадает' if totals.is_total_matched else 'не совпадает'}")
        if not totals.is_total_matched and totals.difference_amount is not None:
            print(
                f"! Сумма позиций ({totals.items_total_amount}) не совпадает с итогом чека "
                f"({totals.receipt_total_amount}). Разница: {totals.difference_amount}"
            )

    items = _items_from_state(state)
    if items:
        print("\nПозиции:")
        for i, item in enumerate(items, 1):
            category = item.get("category", "—")
            print(
                f"  {i}. {item.get('name')} — {item.get('total_price')} "
                f"{state.get('currency', 'RUB')} — {category}"
            )

    for warning in state.get("warnings") or []:
        print(f"! {warning}")


def ask_final_confirmation() -> bool:
    answer = input("\nСохранить результат в PostgreSQL и Qdrant? [y/n]: ").strip().lower()
    return answer in ("y", "yes", "д", "да")
