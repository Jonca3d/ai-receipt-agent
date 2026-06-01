from receiptflow.cli.hitl import _collect_categories_hitl, _collect_reconcile_hitl, collect_hitl_response


def test_collect_hitl_response_accept_reconcile(monkeypatch):
    inputs = iter(["a"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    state = {
        "hitl_stage": "reconcile",
        "hitl_reason": "Не удалось сверить итог",
        "store_name": "Store",
        "receipt_total_amount": "100.00",
        "currency": "RUB",
        "extracted_json": [{"name": "Item", "total_price": "100.00"}],
    }

    result = _collect_reconcile_hitl(state)
    assert result["hitl_action"] == "accept"
    assert "items_with_categories" not in result
    assert result["resolved_payload"]["items"][0]["name"] == "Item"


def test_collect_hitl_response_reject(monkeypatch):
    inputs = iter(["r"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    state = {"hitl_reason": "test", "hitl_stage": "reconcile", "extracted_json": []}
    result = collect_hitl_response(state)
    assert result["user_rejected"] is True
    assert result["hitl_action"] == "reject"


def test_reconcile_edit_does_not_prompt_category(monkeypatch):
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        if "Выбор" in prompt:
            return "e"
        if "Сохранить правки" in prompt:
            return "y"
        return ""

    monkeypatch.setattr("builtins.input", fake_input)

    state = {
        "hitl_stage": "reconcile",
        "hitl_reason": "Не удалось сверить итог",
        "currency": "RUB",
        "extracted_json": [{"name": "Item", "total_price": "50.00"}],
    }
    _collect_reconcile_hitl(state)
    assert not any("Категория" in p or "категория" in p.lower() for p in prompts)


def test_categories_edit_prompts_category(monkeypatch):
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        if "Выбор" in prompt:
            return "e"
        if "Сохранить правки" in prompt:
            return "y"
        return ""

    monkeypatch.setattr("builtins.input", fake_input)

    state = {
        "hitl_stage": "categories",
        "hitl_reason": "Низкая уверенность в категориях",
        "items_with_categories": [
            {"name": "Item", "total_price": "50.00", "category": "Прочее", "category_confidence": 0.5}
        ],
    }
    _collect_categories_hitl(state)
    assert any("категор" in p.lower() for p in prompts)
