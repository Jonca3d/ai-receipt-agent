"""Qdrant: хранение паттернов чеков и успешных промптов."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from receiptflow.config import settings
from receiptflow.services.embedding_service import embed_text

COLLECTION_NAME = "receipt_patterns"
SIGNATURE_MAX_LINES = 15


def _get_client() -> QdrantClient:
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
        timeout=10,
    )


def build_pattern_signature(state: dict[str, Any]) -> str:
    text = state.get("ocr_text") or state.get("raw_text") or ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = "\n".join(lines[:SIGNATURE_MAX_LINES])
    store = state.get("store_name") or ""
    items = state.get("items_with_categories") or state.get("extracted_json") or []
    item_count = len(items)
    signature = f"store:{store}\nitems:{item_count}\n{header}"
    signature = re.sub(r"\s+", " ", signature.lower()).strip()
    return signature


def ensure_collection(vector_size: int) -> None:
    client = _get_client()
    collections = {c.name for c in client.get_collections().collections}
    if COLLECTION_NAME in collections:
        return
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
    )


def save_receipt_pattern(state: dict[str, Any]) -> str:
    signature = build_pattern_signature(state)
    vector = embed_text(signature)
    ensure_collection(len(vector))

    pattern_id = str(uuid.uuid4())
    input_data = state.get("input_data") or {}
    user_id = str(input_data.get("user_id", "cli_user"))
    receipt_id = str(state.get("receipt_id") or "")

    payload = {
        "store_name": state.get("store_name") or "",
        "user_id": user_id,
        "receipt_id": receipt_id,
        "pattern_signature": signature,
        "successful_prompts": state.get("successful_prompts") or {},
        "models_used": state.get("llm_models_used") or {},
        "created_at": datetime.now(UTC).isoformat(),
    }

    client = _get_client()
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            qmodels.PointStruct(
                id=pattern_id,
                vector=vector,
                payload=payload,
            )
        ],
    )
    return pattern_id


def find_similar_patterns(
    signature: str,
    store_name: str | None = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Набросок поиска похожих паттернов для будущего matching."""
    vector = embed_text(signature)
    ensure_collection(len(vector))

    query_filter = None
    if store_name:
        query_filter = qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="store_name",
                    match=qmodels.MatchValue(value=store_name),
                )
            ]
        )

    client = _get_client()
    results = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=vector,
        query_filter=query_filter,
        limit=limit,
    )
    return [
        {
            "id": str(hit.id),
            "score": hit.score,
            "payload": hit.payload or {},
        }
        for hit in results
    ]
