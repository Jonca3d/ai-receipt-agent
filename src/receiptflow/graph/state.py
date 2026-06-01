from typing import Any, Dict, List, Literal, Optional, TypedDict

HitlStage = Literal["extraction", "reconcile", "categories"]

class ReceiptState(TypedDict, total=False):
    input_data: Dict[str, Any]
    session_id: str

    input_type: str
    source_file_uri: Optional[str]

    raw_text: Optional[str]
    ocr_text: Optional[str]
    asr_text: Optional[str]

    is_receipt: bool
    receipt_detection_confidence: Optional[float]

    store_name: Optional[str]
    receipt_datetime: Optional[str]
    receipt_date_source: Optional[str]
    receipt_total_amount: Optional[str]
    currency: str

    pattern_id: Optional[str]
    pattern_prompt: Optional[str]
    pattern_confidence: Optional[float]

    extracted_json: List[Dict[str, Any]]
    json_valid: bool
    validation_errors: List[str]
    extraction_attempts: int

    items_total_amount: Optional[str]
    total_difference_amount: Optional[str]
    is_total_matched: Optional[bool]
    total_reconciliation_warnings: List[str]
    reconcile_override: bool

    normalized_items: List[Dict[str, Any]]
    items_with_categories: List[Dict[str, Any]]
    avg_category_confidence: Optional[float]

    needs_user_input: bool
    hitl_reason: Optional[str]
    hitl_stage: Optional[HitlStage]
    user_feedback: Optional[str]
    user_confirmed: bool
    hitl_action: Optional[str]
    resolved_payload: Optional[Dict[str, Any]]

    receipt_id: Optional[str]
    input_message_id: Optional[str]

    successful_prompts: Dict[str, str]
    llm_models_used: Dict[str, str]
    hitl_session_id: Optional[str]
    user_rejected: bool

    final_result: Optional[Dict[str, Any]]
    warnings: List[str]
