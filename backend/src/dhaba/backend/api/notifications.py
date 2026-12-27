"""Authenticated in-app inbox and administrator broadcasts."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints, field_validator
from sqlalchemy import select

from dhaba.backend.api.deps import AdminUser, CurrentUser, DbDep
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.notification import Notification
from dhaba.backend.services.inbox import notify_role

router = APIRouter(tags=["notifications"])


class NotificationResponse(BaseModel):
    id: UUID
    title: str
    message: str
    order_id: UUID | None
    created_at: datetime
    read_at: datetime | None

    model_config = {"from_attributes": True}

    @field_validator("created_at", "read_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc) if value is not None else None


class Broadcast(BaseModel):
    type: str = "in_app"
    target_users: list[UUID] | None = Field(default=None, min_length=1, max_length=500)
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@router.get("/notifications", response_model=list[NotificationResponse])
async def inbox(db: DbDep, user: CurrentUser, unread_only: bool = False, offset: int = Query(0, ge=0)):
    query = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.read_at.is_(None))
    return (await db.scalars(query.order_by(Notification.created_at.desc(), Notification.id).offset(offset).limit(50))).all()


@router.put("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(notification_id: UUID, db: DbDep, user: CurrentUser):
    notification = await db.scalar(select(Notification).where(
        Notification.id == notification_id, Notification.user_id == user.id,
    ).with_for_update())
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        await db.flush()
    return notification


@router.post("/admin/notifications/send", status_code=202)
async def broadcast(data: Broadcast, db: DbDep, admin: AdminUser):
    if data.type != "in_app":
        raise HTTPException(status_code=400, detail="Only in-app notifications are supported")
    try:
        recipients = await notify_role(db, "customer", data.title, data.message, data.target_users)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.add(AuditLog(user_id=admin.id, target_id=uuid4(), target_table="notifications",
                    action="notification_sent", details={"recipient_count": recipients}))
    return {"recipient_count": recipients}
