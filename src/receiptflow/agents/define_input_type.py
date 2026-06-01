from receiptflow.graph.state import ReceiptState

def define_input_type(state: ReceiptState) -> dict:
    input_data = state.get("input_data", {})
    input_type = input_data.get("input_type", "unknown")
    
    if input_type == "unknown":
        return {
            "input_type": input_type,
            "needs_user_input": True,
            "hitl_reason": "Не удалось определить тип входных данных."
        }
        
    return {"input_type": input_type}
