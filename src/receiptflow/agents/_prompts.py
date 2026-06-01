from receiptflow.graph.state import ReceiptState


def merge_prompt_tracking(
    state: ReceiptState,
    task: str,
    prompt: str,
    model: str,
) -> dict:
    prompts = dict(state.get("successful_prompts") or {})
    models = dict(state.get("llm_models_used") or {})
    prompts[task] = prompt
    models[task] = model
    return {"successful_prompts": prompts, "llm_models_used": models}
