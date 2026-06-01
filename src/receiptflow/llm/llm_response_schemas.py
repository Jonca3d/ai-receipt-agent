from pydantic import BaseModel, Field


class ReceiptCheckResponse(BaseModel):
    is_receipt: bool
    confidence: float = 0.0
    reason: str = ""


class ReceiptMetadataResponse(BaseModel):
    store_name: str | None = None
    store_address: str | None = None
    store_tax_id: str | None = None
    receipt_datetime: str | None = None
    receipt_total_amount: float | str | None = None
    currency: str = "RUB"


class ExtractedItemPayload(BaseModel):
    name: str
    quantity: float | int | str = 1
    unit: str | None = "шт"
    price_per_unit: float | str | None = None
    total_price: float | str
    raw_line: str | None = None


class ItemsExtractionResponse(BaseModel):
    items: list[ExtractedItemPayload] = Field(default_factory=list)


class CategorizedItemPayload(BaseModel):
    name: str
    category: str
    confidence: float = 0.0
    reason: str = ""


class CategoryAssignmentResponse(BaseModel):
    items: list[CategorizedItemPayload] = Field(default_factory=list)
