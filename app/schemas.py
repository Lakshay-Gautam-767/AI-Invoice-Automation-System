from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class InvoiceItemIn(BaseModel):
    description: str = Field(min_length=1)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)

class InvoiceCreate(BaseModel):
    customer_name: str = Field(min_length=1)
    customer_email: str | None = None
    customer_address: str | None = None
    invoice_date: date = Field(default_factory=date.today)
    due_date: date | None = None
    currency: str = Field(default="INR", min_length=3, max_length=3)
    payment_method: str | None = None
    items: list[InvoiceItemIn] = Field(min_length=1)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()

class InvoiceItemOut(InvoiceItemIn):
    model_config = ConfigDict(from_attributes=True)
    line_subtotal: Decimal
    tax_amount: Decimal
    line_total: Decimal

class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invoice_number: str
    customer_name: str
    customer_email: str | None
    customer_address: str | None
    invoice_date: date
    due_date: date | None
    currency: str
    payment_method: str | None
    subtotal: Decimal
    tax_total: Decimal
    total: Decimal
    status: str
    source_filename: str | None
    pdf_path: str | None
    created_at: datetime
    items: list[InvoiceItemOut]

class ValidationIssue(BaseModel):
    field: str
    message: str
    severity: str = "error"

class ValidationOut(BaseModel):
    invoice_id: int
    valid: bool
    issues: list[ValidationIssue]
    checked_at: datetime

class ProcessOut(BaseModel):
    invoices: list[InvoiceOut]
    validation: list[ValidationOut]
