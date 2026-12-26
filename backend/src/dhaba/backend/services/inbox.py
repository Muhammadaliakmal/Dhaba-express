"""Persist in-app events in the same transaction as their source changes."""

from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.ingredient import Ingredient
from dhaba.backend.models.notification import Notification
from dhaba.backend.models.order import Order
from dhaba.backend.models.user import User


def order_event(db: AsyncSession, order: Order, *, staff_id: UUID | None = None,
                previous_status: str | None = None) -> None:
    status = order.status.replace("_", " ")
    db.add(Notification(user_id=order.user_id, order_id=order.id,
                        title="Order update", message=f"Your order is {status}."))
    if staff_id is not None:
        db.add(AuditLog(user_id=staff_id, target_id=order.id, target_table="orders",
                        action="order_status_updated", details={"before": previous_status, "status": order.status}))


async def notify_role(db: AsyncSession, role: str, title: str, message: str,
                      recipients: list[UUID] | None = None) -> int:
    query = select(User.id).where(User.role == role, User.is_active)
    if recipients is not None:
        query = query.where(User.id.in_(recipients))
    if recipients is not None:
        ids = list(await db.scalars(query))
        if set(ids) != set(recipients):
            raise ValueError("Some notification recipients are not active customers")
        if ids:
            await db.execute(insert(Notification), [
                {"user_id": user_id, "title": title, "message": message} for user_id in ids
            ])
        return len(ids)
    count = 0
    after = None
    while True:
        page = query.order_by(User.id).limit(500)
        if after is not None:
            page = page.where(User.id > after)
        ids = list(await db.scalars(page))
        if not ids:
            return count
        await db.execute(insert(Notification), [
            {"user_id": user_id, "title": title, "message": message} for user_id in ids
        ])
        count += len(ids)
        after = ids[-1]


async def low_stock_event(db: AsyncSession, ingredient: Ingredient, previously_low: bool) -> None:
    if ingredient.is_active and ingredient.is_low_stock and not previously_low:
        await notify_role(db, "admin", "Low stock",
                          f"{ingredient.name} has {ingredient.current_stock} {ingredient.unit} remaining.")
