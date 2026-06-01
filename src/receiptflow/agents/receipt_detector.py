from receiptflow.agents._prompts import merge_prompt_tracking
from receiptflow.agents._text import get_receipt_text
from receiptflow.graph.state import ReceiptState
from receiptflow.llm.llm_response_schemas import ReceiptCheckResponse
from receiptflow.llm.runner import get_llm_client, get_model_for_task, use_mock_llm


def check_receipt(state: ReceiptState) -> dict:
    text = get_receipt_text(state)
    if not text:
        return {"is_receipt": False, "receipt_detection_confidence": 0.0}

    if use_mock_llm():
        return {"is_receipt": True, "receipt_detection_confidence": 0.95}

    client = get_llm_client()
    if not client.is_available():
        raise ConnectionError(
            f"LLM-провайдер «{client.provider_name}» недоступен. "
            "Проверьте настройки в .env (OLLAMA_BASE_URL или OPENROUTER_API_KEY)."
        )

    prompt = client.render_prompt("check_receipt.jinja2", text=text)
    model = get_model_for_task("classify_receipt")
    result = client.generate_structured_sync(
        model,
        prompt,
        ReceiptCheckResponse,
        temperature=0.0,
        think=False,
    )

    return {
        "is_receipt": result.is_receipt,
        "receipt_detection_confidence": result.confidence,
        "warnings": [] if result.is_receipt else [result.reason],
        **merge_prompt_tracking(state, "classify_receipt", prompt, model),
    }
