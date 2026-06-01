import json
from pathlib import Path

import yaml

from receiptflow.agents._prompts import merge_prompt_tracking
from receiptflow.graph.state import ReceiptState
from receiptflow.llm.llm_response_schemas import CategoryAssignmentResponse
from receiptflow.llm.runner import get_llm_client, get_model_for_task, use_mock_llm
from receiptflow.utils.thresholds import get_threshold

_CATEGORIES_PATH = Path(__file__).resolve().parents[3] / "config" / "categories.yaml"


def _load_categories() -> list[dict]:
    if not _CATEGORIES_PATH.exists():
        return [{"name": "Прочее", "description": "Прочие расходы"}]
    with open(_CATEGORIES_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("categories", [])


def categorize_items(state: ReceiptState) -> dict:
    items = state.get("normalized_items") or state.get("extracted_json", [])
    if not items:
        return {"items_with_categories": []}

    if use_mock_llm():
        categorized = []
        for item in items:
            copy = dict(item)
            copy["category"] = "Прочее"
            copy["category_confidence"] = 0.9
            categorized.append(copy)
        return {
            "items_with_categories": categorized,
            "avg_category_confidence": 0.9,
            "extracted_json": categorized,
        }

    client = get_llm_client()
    categories = _load_categories()
    items_for_prompt = [{"name": i.get("name"), "total_price": i.get("total_price")} for i in items]
    prompt = client.render_prompt(
        "categorize.jinja2",
        categories=categories,
        items_json=json.dumps(items_for_prompt, ensure_ascii=False, indent=2),
    )
    model = get_model_for_task("assign_categories")
    result = client.generate_structured_sync(
        model, prompt, CategoryAssignmentResponse, temperature=0.0
    )

    by_name = {c.name.strip().lower(): c for c in result.items}
    categorized = []
    confidences = []
    for item in items:
        copy = dict(item)
        key = (item.get("name") or "").strip().lower()
        cat = by_name.get(key)
        if cat:
            copy["category"] = cat.category
            copy["category_confidence"] = cat.confidence
            confidences.append(cat.confidence)
        else:
            copy["category"] = "Прочее"
            copy["category_confidence"] = 0.5
            confidences.append(0.5)
        categorized.append(copy)

    avg_conf = sum(confidences) / len(confidences) if confidences else None
    min_avg = get_threshold("categorization", "avg_min_confidence", default=0.80)
    result_payload = {
        "items_with_categories": categorized,
        "avg_category_confidence": avg_conf,
        "extracted_json": categorized,
    }
    if not use_mock_llm():
        result_payload.update(merge_prompt_tracking(state, "assign_categories", prompt, model))
    if avg_conf is not None and avg_conf < min_avg:
        result_payload["needs_user_input"] = True
        result_payload["hitl_reason"] = "Низкая уверенность в категориях"
        result_payload["hitl_stage"] = "categories"
    return result_payload
