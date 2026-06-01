from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from receiptflow.agents.categorizer import categorize_items
from receiptflow.agents.data_extractor import extract_items_json
from receiptflow.agents.define_input_type import define_input_type
from receiptflow.agents.json_validator import validate_json
from receiptflow.agents.metadata_extractor import extract_receipt_metadata
from receiptflow.agents.prepare_text import prepare_text
from receiptflow.agents.receipt_detector import check_receipt
from receiptflow.agents.resolve_hitl import resolve_hitl
from receiptflow.agents.total_reconciler import reconcile_total
from receiptflow.graph.debug import wrap_node
from receiptflow.graph.state import ReceiptState


def request_user_confirmation(state: ReceiptState) -> dict:
    return {"needs_user_input": True}


def finalize(state: ReceiptState) -> dict:
    return {"final_result": state}


def route_after_resolve_hitl(state: ReceiptState):
    if state.get("user_rejected"):
        return "finalize"

    stage = state.get("hitl_stage")
    action = state.get("hitl_action", "accept")

    if stage == "extraction":
        return "reconcile_total" if action == "accept" else "extract_items_json"
    if stage == "reconcile":
        return "reconcile_total"
    if stage == "categories":
        return "finalize"

    reason = (state.get("hitl_reason") or "").lower()
    if "json" in reason or "извлеч" in reason:
        return "extract_items_json" if action == "edit" else "reconcile_total"
    if "итог" in reason or "свер" in reason:
        return "reconcile_total"
    return "finalize"


def create_workflow(*, with_checkpointer: bool = True):
    workflow = StateGraph(ReceiptState)

    workflow.add_node("define_input_type", wrap_node("define_input_type", define_input_type))
    workflow.add_node("prepare_text", wrap_node("prepare_text", prepare_text))
    workflow.add_node("check_receipt", wrap_node("check_receipt", check_receipt))
    workflow.add_node(
        "extract_receipt_metadata",
        wrap_node("extract_receipt_metadata", extract_receipt_metadata),
    )
    workflow.add_node("extract_items_json", wrap_node("extract_items_json", extract_items_json))
    workflow.add_node("validate_json", wrap_node("validate_json", validate_json))
    workflow.add_node("reconcile_total", wrap_node("reconcile_total", reconcile_total))
    workflow.add_node("categorize_items", wrap_node("categorize_items", categorize_items))
    workflow.add_node(
        "request_user_confirmation",
        wrap_node("request_user_confirmation", request_user_confirmation),
    )
    workflow.add_node("resolve_hitl", wrap_node("resolve_hitl", resolve_hitl))
    workflow.add_node("finalize", wrap_node("finalize", finalize))

    workflow.set_entry_point("define_input_type")

    workflow.add_edge("define_input_type", "prepare_text")
    workflow.add_edge("prepare_text", "check_receipt")

    def route_after_check(state: ReceiptState):
        if state.get("is_receipt"):
            return "extract_receipt_metadata"
        return "finalize"

    workflow.add_conditional_edges("check_receipt", route_after_check)

    workflow.add_edge("extract_receipt_metadata", "extract_items_json")
    workflow.add_edge("extract_items_json", "validate_json")

    def route_after_validation(state: ReceiptState):
        if state.get("json_valid"):
            return "reconcile_total"
        if state.get("needs_user_input"):
            return "request_user_confirmation"
        return "extract_items_json"

    workflow.add_conditional_edges("validate_json", route_after_validation)

    def route_after_reconcile(state: ReceiptState):
        if state.get("needs_user_input"):
            return "request_user_confirmation"
        return "categorize_items"

    workflow.add_conditional_edges("reconcile_total", route_after_reconcile)

    def route_after_categorize(state: ReceiptState):
        if state.get("needs_user_input"):
            return "request_user_confirmation"
        return "finalize"

    workflow.add_conditional_edges("categorize_items", route_after_categorize)

    workflow.add_edge("request_user_confirmation", "resolve_hitl")
    workflow.add_conditional_edges("resolve_hitl", route_after_resolve_hitl)
    workflow.add_edge("finalize", END)

    if with_checkpointer:
        return workflow.compile(
            checkpointer=MemorySaver(),
            interrupt_before=["request_user_confirmation"],
        )
    return workflow.compile()
