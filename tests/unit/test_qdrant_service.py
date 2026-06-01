from unittest.mock import MagicMock, patch

from receiptflow.services.qdrant_service import (
    build_pattern_signature,
    save_receipt_pattern,
)


def test_build_pattern_signature_normalizes_text():
    state = {
        "store_name": "Пятёрочка",
        "ocr_text": "ПЯТЁРОЧКА\n  Хлеб   50.00\nИТОГО 50.00",
        "extracted_json": [{"name": "Хлеб", "total_price": "50.00"}],
    }
    signature = build_pattern_signature(state)
    assert "store:пятёрочка" in signature
    assert "items:1" in signature


@patch("receiptflow.services.qdrant_service.embed_text", return_value=[0.1, 0.2, 0.3])
@patch("receiptflow.services.qdrant_service._get_client")
def test_save_receipt_pattern_payload(mock_get_client, mock_embed):
    mock_client = MagicMock()
    mock_client.get_collections.return_value.collections = []
    mock_get_client.return_value = mock_client

    state = {
        "input_data": {"user_id": "u1"},
        "store_name": "Store",
        "raw_text": "test receipt",
        "extracted_json": [],
        "successful_prompts": {"extract_items": "prompt text"},
        "llm_models_used": {"extract_items": "test-model"},
        "receipt_id": "rid-1",
    }

    pattern_id = save_receipt_pattern(state)
    assert pattern_id
    mock_client.create_collection.assert_called_once()
    mock_client.upsert.assert_called_once()
    point = mock_client.upsert.call_args.kwargs["points"][0]
    assert point.payload["successful_prompts"]["extract_items"] == "prompt text"
    assert point.payload["receipt_id"] == "rid-1"
