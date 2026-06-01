from receiptflow.graph.state import ReceiptState
from receiptflow.ocr.paddle_service import OCRService


def prepare_text(state: ReceiptState) -> dict:
    """Подготавливает raw_text/ocr_text из входа (текст или изображение)."""
    input_data = state.get("input_data", {})
    input_type = state.get("input_type") or input_data.get("input_type")

    if state.get("raw_text") or state.get("ocr_text"):
        return {}

    if input_type == "text":
        content = input_data.get("content")
        if isinstance(content, str) and content.strip():
            return {"raw_text": content.strip()}
        return {}

    if input_type == "image":
        image_path = state.get("source_file_uri") or input_data.get("content_uri")
        if not image_path:
            return {"warnings": ["Не указан путь к изображению"]}
        ocr = OCRService()
        text = ocr.extract_text(image_path)
        return {"ocr_text": text, "raw_text": text}

    return {}
