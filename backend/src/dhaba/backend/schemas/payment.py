"""Payment-related schemas."""

from datetime import datetime, timezone
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, Field, field_validator
from typing import Literal, Optional


class PaymentVerify(BaseModel):
    verified: bool


class PaymentResponse(BaseModel):
    id: UUID
    order_id: UUID
    method: str
    status: str
    amount_cents: int
    verified_by: Optional[UUID] = None
    verified_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class StaffPaymentResponse(PaymentResponse):
    receipt_recorded_by: UUID | None
    received_at: datetime | None
    receipt_status: Literal["recorded", "reconciled"] | None

    @field_validator("verified_at", "received_at")
    @classmethod
    def serialize_with_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class CashReconciliation(BaseModel):
    order_id: UUID
    amount_cents: int = Field(gt=0)
    received_at: AwareDatetime


class PaymentCreate(BaseModel):
    order_id: UUID
    method: Literal["advance_deposit", "cod", "pickup"]
    amount_cents: int = Field(gt=0)
