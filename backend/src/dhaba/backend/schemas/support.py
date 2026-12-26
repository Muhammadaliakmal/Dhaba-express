"""Support ticket schemas."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from typing import Literal, Optional


class SupportTicketCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=5000)


class SupportTicketResponse(BaseModel):
    id: UUID
    user_id: UUID
    subject: str
    status: str
    message: str
    admin_reply: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminReply(BaseModel):
    reply: str = Field(min_length=1, max_length=5000)
    status: Literal["open", "in_progress", "resolved", "closed"] = "resolved"
