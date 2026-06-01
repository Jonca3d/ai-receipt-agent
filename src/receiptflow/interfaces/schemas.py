from typing import Literal, Any, Optional
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

class InputData(BaseModel):
    source: Literal["telegram", "vk", "discord", "email", "web", "cli"]
    user_id: str
    chat_id: Optional[str] = None
    message_id: Optional[str] = None
    input_type: Literal["image", "voice", "text", "email", "file", "unknown"]
    content: Optional[bytes] = None
    content_uri: Optional[str] = None
    mime_type: Optional[str] = None
    received_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)

class ReceiptItem(BaseModel):
    name: str
    normalized_name: Optional[str] = None
    quantity: Decimal = Decimal("1")
    unit: Optional[str] = None
    price_per_unit: Optional[Decimal] = None
    total_price: Decimal
    category: Optional[str] = None
    category_confidence: Optional[float] = None
    normalization_confidence: Optional[float] = None
    raw_line: Optional[str] = None

class ReceiptTotals(BaseModel):
    receipt_total_amount: Optional[Decimal] = None
    items_total_amount: Optional[Decimal] = None
    difference_amount: Optional[Decimal] = None
    is_total_matched: Optional[bool] = None
    tolerance_amount: Decimal = Decimal("0.02")

class ReceiptExtractionResult(BaseModel):
    is_receipt: bool
    store_name: Optional[str] = None
    store_address: Optional[str] = None
    store_tax_id: Optional[str] = None
    receipt_datetime: Optional[datetime] = None
    receipt_date_source: Literal["ocr", "llm", "user", "message_received_at", "unknown"] = "unknown"
    currency: str = "RUB"
    items: list[ReceiptItem] = Field(default_factory=list)
    totals: ReceiptTotals
    warnings: list[str] = Field(default_factory=list)
    confidence: Optional[float] = None
