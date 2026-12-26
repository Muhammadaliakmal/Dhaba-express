"""Cash payment records and verification."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.payment import Payment
from dhaba.backend.repositories.payment import PaymentRepository
from dhaba.backend.services.order import OrderService


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.payment_repo = PaymentRepository(db)

    async def create_payment(self, order_id: UUID, method: str, amount_cents: int, customer_id: UUID):
        order = await OrderService(self.db).get_order(order_id, customer_id, lock=True)
        if order.status in {"cancelled", "rejected"} or amount_cents != order.total_cents:
            raise ValueError("Payment must match an active order total")
        expected = "pickup" if order.pickup_delivery == "pickup" else "cod"
        if method not in {expected, "advance_deposit"}:
            raise ValueError("Cash payment method does not match fulfillment")
        if order.payment:
            raise ValueError("Payment already exists for this order")
        return await self.payment_repo.create(Payment(
            order_id=order_id, method=method, amount_cents=order.total_cents, status="pending",
        ))

    async def verify_payment(self, payment_id: UUID, verified_by: UUID):
        payment = await self.payment_repo.get_by_id(payment_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found")
        order = await OrderService(self.db).get_order(payment.order_id, lock=True)
        # The order lock serializes cash verification, modification and cancellation.
        payment = order.payment
        if payment is None or payment.id != payment_id:
            raise HTTPException(status_code=404, detail="Payment not found")
        if payment.status == "paid":
            return payment
        if order.status in {"cancelled", "rejected"}:
            raise ValueError("Cannot receive cash for a cancelled or rejected order")
        payment.status = "paid"
        payment.verified_by = verified_by
        payment.verified_at = datetime.now(timezone.utc)
        self.db.add(AuditLog(
            user_id=verified_by, target_id=payment.id, target_table="payments", action="cash_received",
        ))
        await self.db.flush()
        return payment

    async def get_payment_by_order(self, order_id: UUID, customer_id: UUID | None):
        order = await OrderService(self.db).get_order(order_id, customer_id)
        if not order.payment:
            raise HTTPException(status_code=404, detail="Payment not found")
        return order.payment
