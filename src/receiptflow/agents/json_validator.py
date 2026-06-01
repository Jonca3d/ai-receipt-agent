from receiptflow.graph.state import ReceiptState
from receiptflow.interfaces.schemas import ReceiptItem
from pydantic import ValidationError

def validate_json(state: ReceiptState) -> dict:
    extracted_json = state.get("extracted_json", [])
    errors = []
    valid = True
    
    validated_items = []
    for i, item_dict in enumerate(extracted_json):
        try:
            validated_item = ReceiptItem(**item_dict)
            validated_items.append(validated_item.model_dump(mode="json"))
        except ValidationError as e:
            valid = False
            errors.append(f"Item {i}: {str(e)}")
            
    attempts = state.get("extraction_attempts", 0)
    
    if not valid:
        if attempts >= 3:
            return {
                "json_valid": False,
                "validation_errors": errors,
                "needs_user_input": True,
                "hitl_reason": "Не удалось извлечь корректные данные из чека после 3 попыток.",
                "hitl_stage": "extraction",
            }
        else:
            return {"json_valid": False, "validation_errors": errors}
            
    return {
        "json_valid": True,
        "validation_errors": [],
        "extracted_json": validated_items
    }
