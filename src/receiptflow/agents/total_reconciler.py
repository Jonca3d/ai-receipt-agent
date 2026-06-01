from receiptflow.graph.state import ReceiptState
from receiptflow.services.calculation_service import CalculationService
from receiptflow.interfaces.schemas import ReceiptItem
from decimal import Decimal

def reconcile_total(state: ReceiptState) -> dict:
    calc_service = CalculationService()
    
    items = []
    for item_dict in state.get("extracted_json", []):
        items.append(ReceiptItem(**item_dict))
        
    receipt_total_str = state.get("receipt_total_amount")
    receipt_total = Decimal(receipt_total_str) if receipt_total_str else None
    
    totals = calc_service.reconcile_total(items, receipt_total)
    
    warnings = state.get("total_reconciliation_warnings", [])
    needs_user_input = state.get("needs_user_input", False)
    hitl_reason = state.get("hitl_reason")
    
    if not totals.is_total_matched and totals.difference_amount is not None:
        if abs(totals.difference_amount) > totals.tolerance_amount:
            warnings.append(f"Сумма позиций ({totals.items_total_amount}) не совпадает с итогом чека ({totals.receipt_total_amount}). Разница: {totals.difference_amount}")
            needs_user_input = True
            hitl_reason = "Не удалось сверить итог. Проверьте позиции и скидки."
            
    return {
        "items_total_amount": str(totals.items_total_amount) if totals.items_total_amount is not None else None,
        "total_difference_amount": str(totals.difference_amount) if totals.difference_amount is not None else None,
        "is_total_matched": totals.is_total_matched,
        "total_reconciliation_warnings": warnings,
        "needs_user_input": needs_user_input,
        "hitl_reason": hitl_reason
    }
