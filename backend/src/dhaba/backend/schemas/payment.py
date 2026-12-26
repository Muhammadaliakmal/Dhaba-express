"""Payment-related schemas."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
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


class PaymentCreate(BaseModel):
    order_id: UUID
    method: Literal["advance_deposit", "cod", "pickup"]
    amount_cents: int = Field(gt=0)
