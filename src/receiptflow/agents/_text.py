from receiptflow.graph.state import ReceiptState


def get_receipt_text(state: ReceiptState) -> str | None:
    return state.get("ocr_text") or state.get("asr_text") or state.get("raw_text")
