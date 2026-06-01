import uuid
from typing import Optional, Any
from datetime import datetime, timezone
from decimal import Decimal
from sqlmodel import SQLModel, Field, Column, JSON, String, Boolean, Numeric, DateTime

class User(SQLModel, table=True):
    __tablename__ = "users"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    external_user_id: str = Field(index=True)
    source: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class InputMessage(SQLModel, table=True):
    __tablename__ = "input_messages"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    source: str
    source_message_id: Optional[str] = None
    input_type: str
    content_uri: Optional[str] = None
    content_hash: Optional[str] = None
    received_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Receipt(SQLModel, table=True):
    __tablename__ = "receipts"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    input_message_id: uuid.UUID = Field(foreign_key="input_messages.id")
    store_name: Optional[str] = None
    store_address: Optional[str] = None
    store_tax_id: Optional[str] = None
    receipt_datetime: Optional[datetime] = None
    receipt_date_source: str = Field(default="unknown")
    currency: str = Field(default="RUB")
    receipt_total_amount: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(12, 2)))
    items_total_amount: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(12, 2)))
    difference_amount: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(12, 2)))
    is_total_matched: Optional[bool] = None
    source_file_uri: Optional[str] = None
    raw_text: Optional[str] = None
    ocr_text: Optional[str] = None
    status: str
    warnings: Any = Field(default=[], sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ReceiptItemModel(SQLModel, table=True):
    __tablename__ = "receipt_items"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    receipt_id: uuid.UUID = Field(foreign_key="receipts.id")
    raw_name: str
    normalized_name: Optional[str] = None
    quantity: Decimal = Field(default=Decimal("1"), sa_column=Column(Numeric(12, 3)))
    unit: Optional[str] = None
    price_per_unit: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(12, 2)))
    total_price: Decimal = Field(sa_column=Column(Numeric(12, 2)))
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    category_confidence: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(4, 3)))
    normalization_confidence: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(4, 3)))
    raw_line: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class KnownAbbreviation(SQLModel, table=True):
    __tablename__ = "known_abbreviations"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: Optional[uuid.UUID] = Field(default=None, foreign_key="users.id")
    original_text: str
    resolved_text: str
    store_name: Optional[str] = None
    confidence: Decimal = Field(sa_column=Column(Numeric(4, 3)))
    source: str
    usage_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class HitlSession(SQLModel, table=True):
    __tablename__ = "hitl_sessions"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    receipt_id: Optional[uuid.UUID] = Field(default=None, foreign_key="receipts.id")
    user_id: Optional[uuid.UUID] = Field(default=None, foreign_key="users.id")
    reason: str
    question: str
    proposed_payload: Any = Field(default=None, sa_column=Column(JSON))
    user_response: Optional[str] = None
    resolved_payload: Any = Field(default=None, sa_column=Column(JSON))
    status: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None

class LlmInteraction(SQLModel, table=True):
    __tablename__ = "llm_interactions"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    session_id: Optional[uuid.UUID] = None
    receipt_id: Optional[uuid.UUID] = None
    model_name: str
    prompt_template: str
    prompt_hash: str
    input_payload: Any = Field(sa_column=Column(JSON))
    output_text: Optional[str] = None
    parsed_output: Any = Field(default=None, sa_column=Column(JSON))
    success: bool
    error: Optional[str] = None
    latency_ms: Optional[int] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
