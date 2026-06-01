"""Интерактивный HITL для CLI."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

from receiptflow.graph.state import ReceiptState

_CATEGORIES_PATH = Path(__file__).resolve().parents[3] / "config" / "categories.yaml"

_STAGE_TITLES = {
    "extraction": "Проверка извлечённых позиций",
    "reconcile": "Сверка позиций и итога",
    "categories": "Подтверждение категорий",
}


def _load_category_names() -> list[str]:
    if not _CATEGORIES_PATH.exists():
        return ["Прочее"]
    with open(_CATEGORIES_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return [c.get("name", "") for c in data.get("categories", []) if c.get("name")]


def _items(state: ReceiptState, *, include_categories: bool = False) -> list[dict[str, Any]]:
    if include_categories:
        source = state.get("items_with_categories") or state.get("extracted_json") or []
    else:
        source = state.get("extracted_json") or []
    return copy.deepcopy(source)


def _base_payload(state: ReceiptState, items: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "hitl_stage": state.get("hitl_stage"),
        "store_name": state.get("store_name"),
        "receipt_total_amount": state.get("receipt_total_amount"),
        "items": items,
        "warnings": state.get("total_reconciliation_warnings") or [],
    }


def display_hitl_prompt(state: ReceiptState) -> None:
    stage = state.get("hitl_stage") or "extraction"
    title = _STAGE_TITLES.get(stage, "Требуется ваше участие (HITL)")
    print(f"\n=== {title} ===")
    print(f"Причина: {state.get('hitl_reason') or '—'}")
    print(f"Магазин: {state.get('store_name') or '—'}")
    print(f"Итог чека: {state.get('receipt_total_amount') or '—'} {state.get('currency', 'RUB')}")
    if state.get("items_total_amount") is not None:
        print(f"Сумма позиций: {state.get('items_total_amount')}")
    if state.get("validation_errors"):
        print("Ошибки валидации:")
        for err in state.get("validation_errors", []):
            print(f"  - {err}")

    show_categories = stage == "categories"
    items = _items(state, include_categories=show_categories)
    if items:
        print("\nПозиции:")
        for i, item in enumerate(items, 1):
            line = f"  {i}. {item.get('name')} — {item.get('total_price')} {state.get('currency', 'RUB')}"
            if show_categories:
                conf = item.get("category_confidence")
                conf_str = f" ({conf:.2f})" if conf is not None else ""
                line += f" — {item.get('category', '—')}{conf_str}"
            print(line)

    for warning in state.get("total_reconciliation_warnings") or []:
        print(f"  ! {warning}")


def _edit_item_fields(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    while True:
        print("\nРедактирование позиций (Enter — оставить без изменений):")
        for i, item in enumerate(items, 1):
            name = input(f"  [{i}] Название [{item.get('name')}]: ").strip()
            if name:
                item["name"] = name
            price = input(f"  [{i}] Сумма [{item.get('total_price')}]: ").strip()
            if price:
                item["total_price"] = price
            qty = input(f"  [{i}] Количество [{item.get('quantity', '1')}]: ").strip()
            if qty:
                item["quantity"] = qty
        confirm = input("Сохранить правки? [y/n]: ").strip().lower()
        if confirm in ("y", "yes", "д", "да", ""):
            return items
        retry = input("Повторить редактирование? [y/n]: ").strip().lower()
        if retry not in ("y", "yes", "д", "да", ""):
            return items


def _edit_categories(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    names = _load_category_names()
    print("\nДоступные категории:", ", ".join(names[:8]), "...")
    while True:
        print("\nРедактирование категорий (Enter — оставить без изменений):")
        for i, item in enumerate(items, 1):
            current = item.get("category", "—")
            category = input(f"  [{i}] {item.get('name')} — категория [{current}]: ").strip()
            if category:
                item["category"] = category
                item["category_confidence"] = 1.0
        confirm = input("Сохранить правки? [y/n]: ").strip().lower()
        if confirm in ("y", "yes", "д", "да", ""):
            return items
        retry = input("Повторить редактирование? [y/n]: ").strip().lower()
        if retry not in ("y", "yes", "д", "да", ""):
            return items


def _reject_response() -> dict[str, Any]:
    return {"user_rejected": True, "hitl_action": "reject"}


def _collect_extraction_hitl(state: ReceiptState) -> dict[str, Any]:
    display_hitl_prompt(state)
    print("\nДействия: [a] принять  [e] редактировать позиции  [r] отклонить")
    choice = input("Выбор: ").strip().lower()
    if choice in ("r", "reject", "отклонить"):
        return _reject_response()

    items = _items(state)
    payload = _base_payload(state, items)
    if choice in ("e", "edit", "редактировать"):
        items = _edit_item_fields(items)
        payload["items"] = items
        return {"resolved_payload": payload, "hitl_action": "edit", "extracted_json": items}
    return {"resolved_payload": payload, "hitl_action": "accept"}


def _collect_reconcile_hitl(state: ReceiptState) -> dict[str, Any]:
    display_hitl_prompt(state)
    print(
        "\nДействия: [a] принять и продолжить  [e] редактировать позиции  "
        "[t] исправить итог  [r] отклонить"
    )
    choice = input("Выбор: ").strip().lower()
    if choice in ("r", "reject", "отклонить"):
        return _reject_response()

    items = _items(state)
    payload = _base_payload(state, items)

    if choice in ("t", "total", "итог"):
        new_total = input(f"Новый итог чека [{state.get('receipt_total_amount')}]: ").strip()
        if new_total:
            payload["receipt_total_amount"] = new_total
        return {
            "resolved_payload": payload,
            "hitl_action": "edit",
            "receipt_total_amount": payload["receipt_total_amount"],
        }

    if choice in ("e", "edit", "редактировать"):
        items = _edit_item_fields(items)
        payload["items"] = items
        return {"resolved_payload": payload, "hitl_action": "edit", "extracted_json": items}

    return {"resolved_payload": payload, "hitl_action": "accept"}


def _collect_categories_hitl(state: ReceiptState) -> dict[str, Any]:
    display_hitl_prompt(state)
    print("\nДействия: [a] принять категории  [e] редактировать категории  [r] отклонить")
    choice = input("Выбор: ").strip().lower()
    if choice in ("r", "reject", "отклонить"):
        return _reject_response()

    items = _items(state, include_categories=True)
    payload = _base_payload(state, items)

    if choice in ("e", "edit", "редактировать"):
        items = _edit_categories(items)
        payload["items"] = items
        return {
            "resolved_payload": payload,
            "hitl_action": "edit",
            "extracted_json": items,
            "items_with_categories": items,
        }

    return {
        "resolved_payload": payload,
        "hitl_action": "accept",
        "extracted_json": items,
        "items_with_categories": items,
    }


def collect_hitl_response(state: ReceiptState) -> dict[str, Any]:
    stage = state.get("hitl_stage")
    if stage == "reconcile":
        return _collect_reconcile_hitl(state)
    if stage == "categories":
        return _collect_categories_hitl(state)
    return _collect_extraction_hitl(state)


def run_graph_with_hitl(workflow, initial_state: ReceiptState, thread_id: str) -> dict[str, Any]:
    config = {"configurable": {"thread_id": thread_id}}
    workflow.invoke(initial_state, config)

    while True:
        snapshot = workflow.get_state(config)
        if not snapshot.next:
            return dict(snapshot.values)

        updates = collect_hitl_response(dict(snapshot.values))
        workflow.update_state(config, updates)
        workflow.invoke(None, config)
