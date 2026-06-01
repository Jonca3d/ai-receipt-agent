from decimal import Decimal

from receiptflow.graph.state import ReceiptState
from receiptflow.interfaces.schemas import ReceiptItem
from receiptflow.services.calculation_service import CalculationService


def reconcile_total(state: ReceiptState) -> dict:
    calc_service = CalculationService()

    items = []
    for item_dict in state.get("extracted_json", []):
        items.append(ReceiptItem(**item_dict))

    receipt_total_str = state.get("receipt_total_amount")
    receipt_total = Decimal(receipt_total_str) if receipt_total_str else None

    totals = calc_service.reconcile_total(items, receipt_total)
    reconcile_override = state.get("reconcile_override", False)

    warnings: list[str] = []
    needs_user_input = False
    hitl_reason = None
    hitl_stage = None
    is_matched = totals.is_total_matched

    if not totals.is_total_matched and totals.difference_amount is not None:
        if abs(totals.difference_amount) > totals.tolerance_amount:
            if reconcile_override:
                is_matched = True
            else:
                warnings.append(
                    f"Сумма позиций ({totals.items_total_amount}) не совпадает с итогом чека "
                    f"({totals.receipt_total_amount}). Разница: {totals.difference_amount}"
                )
                needs_user_input = True
                hitl_reason = "Не удалось сверить итог. Проверьте позиции и скидки."
                hitl_stage = "reconcile"

    result: dict = {
        "items_total_amount": str(totals.items_total_amount)
        if totals.items_total_amount is not None
        else None,
        "total_difference_amount": str(totals.difference_amount)
        if totals.difference_amount is not None
        else None,
        "is_total_matched": is_matched,
        "total_reconciliation_warnings": warnings,
        "needs_user_input": needs_user_input,
        "hitl_reason": hitl_reason,
        "reconcile_override": False,
    }
    if hitl_stage:
        result["hitl_stage"] = hitl_stage
    return result
