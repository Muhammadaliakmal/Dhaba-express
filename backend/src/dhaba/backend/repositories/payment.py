"""Payment repository for data access operations."""

from uuid import UUID
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.payment import Payment


class PaymentRepository:
    """Repository for Payment model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_order(self, order_id: UUID) -> Payment | None:
        result = await self.db.execute(
            select(Payment).where(Payment.order_id == order_id)
        )
        return result.scalar_one_or_none()

    async def create(self, payment: Payment) -> Payment:
        self.db.add(payment)
        await self.db.flush()
        await self.db.refresh(payment)
        return payment

    async def verify(
        self, payment_id: UUID, verified_by: UUID
    ) -> Payment | None:
        payment = await self.get_by_id(payment_id)
        if payment and payment.status == "pending":
            payment.status = "verified"
            payment.verified_by = verified_by
            payment.verified_at = datetime.utcnow()
            await self.db.flush()
            await self.db.refresh(payment)
        return payment

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        return result.scalar_one_or_none()