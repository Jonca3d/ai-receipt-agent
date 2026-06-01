from receiptflow.graph.state import ReceiptState
from receiptflow.graph.workflow import route_after_resolve_hitl


def test_reconcile_accept_routes_to_reconcile_total():
    state: ReceiptState = {
        "hitl_stage": "reconcile",
        "hitl_action": "accept",
    }
    assert route_after_resolve_hitl(state) == "reconcile_total"


def test_reconcile_edit_routes_to_reconcile_total():
    state: ReceiptState = {
        "hitl_stage": "reconcile",
        "hitl_action": "edit",
    }
    assert route_after_resolve_hitl(state) == "reconcile_total"


def test_categories_accept_routes_to_finalize():
    state: ReceiptState = {
        "hitl_stage": "categories",
        "hitl_action": "accept",
    }
    assert route_after_resolve_hitl(state) == "finalize"


def test_extraction_accept_routes_to_reconcile_total():
    state: ReceiptState = {
        "hitl_stage": "extraction",
        "hitl_action": "accept",
    }
    assert route_after_resolve_hitl(state) == "reconcile_total"


def test_extraction_edit_routes_to_extract_items():
    state: ReceiptState = {
        "hitl_stage": "extraction",
        "hitl_action": "edit",
    }
    assert route_after_resolve_hitl(state) == "extract_items_json"


def test_reject_routes_to_finalize():
    state: ReceiptState = {
        "hitl_stage": "reconcile",
        "user_rejected": True,
    }
    assert route_after_resolve_hitl(state) == "finalize"
