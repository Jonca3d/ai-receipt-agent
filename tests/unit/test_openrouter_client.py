from unittest.mock import MagicMock, patch

import httpx
import pytest

from receiptflow.llm.llm_response_schemas import ReceiptCheckResponse
from receiptflow.llm.openrouter_client import OpenRouterClient


def test_is_available_false_without_api_key():
    client = OpenRouterClient(api_key="")
    assert client.is_available() is False


@patch("receiptflow.llm.openrouter_client.httpx.get")
def test_is_available_true_with_api_key(mock_get):
    mock_get.return_value = MagicMock(status_code=200)
    client = OpenRouterClient(api_key="test-key")
    assert client.is_available() is True


@patch("receiptflow.llm.openrouter_client.httpx.post")
def test_generate_structured_sync(mock_post):
    mock_post.return_value = MagicMock(
        status_code=200,
        raise_for_status=lambda: None,
        json=lambda: {
            "choices": [
                {
                    "message": {
                        "content": '{"is_receipt": true, "confidence": 0.95, "reason": "ok"}'
                    }
                }
            ]
        },
    )
    client = OpenRouterClient(api_key="test-key")
    result = client.generate_structured_sync(
        "google/gemma-2-9b-it:free",
        "test prompt",
        ReceiptCheckResponse,
    )
    assert result.is_receipt is True
    assert result.confidence == 0.95

    call_kwargs = mock_post.call_args.kwargs
    assert call_kwargs["json"]["response_format"] == {"type": "json_object"}
    assert call_kwargs["headers"]["Authorization"] == "Bearer test-key"


@patch("receiptflow.llm.openrouter_client.httpx.post")
def test_generate_structured_sync_http_error(mock_post):
    mock_post.return_value = MagicMock(
        raise_for_status=lambda: (_ for _ in ()).throw(httpx.HTTPError("fail"))
    )
    client = OpenRouterClient(api_key="test-key")
    with pytest.raises(ValueError, match="OpenRouter"):
        client.generate_structured_sync(
            "google/gemma-2-9b-it:free",
            "test prompt",
            ReceiptCheckResponse,
            max_retries=1,
        )
