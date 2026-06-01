from decimal import Decimal
from typing import List

from receiptflow.interfaces.schemas import ReceiptItem, ReceiptTotals


class CalculationService:
    def sum_items(self, items: List[ReceiptItem]) -> Decimal:
        """
        Складывает total_price всех позиций.
        """
        return sum((item.total_price for item in items), Decimal("0.0"))

    def reconcile_total(
        self,
        items: List[ReceiptItem],
        receipt_total_amount: Decimal | None,
        tolerance: Decimal = Decimal("0.02"),
    ) -> ReceiptTotals:
        """
        Сверяет сумму позиций с итогом чека.
        """
        items_total_amount = self.sum_items(items)

        if receipt_total_amount is None:
            return ReceiptTotals(
                receipt_total_amount=None,
                items_total_amount=items_total_amount,
                difference_amount=None,
                is_total_matched=None,
                tolerance_amount=tolerance,
            )

        difference = receipt_total_amount - items_total_amount
        is_matched = abs(difference) <= tolerance

        return ReceiptTotals(
            receipt_total_amount=receipt_total_amount,
            items_total_amount=items_total_amount,
            difference_amount=difference,
            is_total_matched=is_matched,
            tolerance_amount=tolerance,
        )
