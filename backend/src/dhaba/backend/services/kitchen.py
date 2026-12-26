"""FIFO kitchen operations on committed order state."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.core.config import settings
from dhaba.backend.repositories.order import OrderRepository
from dhaba.backend.services.order import OrderService
from dhaba.backend.services.inbox import order_event

# A transaction-level lock shared by all PostgreSQL workers that start preparations.
_KITCHEN_START_LOCK = 218722


class KitchenService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(db)

    async def get_waiting_queue(self):
        return await self.order_repo.get_waiting_orders()

    async def get_kitchen_status(self):
        count = await self.order_repo.get_preparing_count()
        return {
            "orders_preparing": count,
            "orders_waiting": len(await self.get_waiting_queue()),
            "max_simultaneous_preparing": settings.STOVES,
            "slots_available": max(0, settings.STOVES - count),
        }

    async def start_preparing(self, order_id: UUID, staff_id: UUID):
        if self.db.get_bind().dialect.name == "postgresql":
            await self.db.execute(select(func.pg_advisory_xact_lock(_KITCHEN_START_LOCK)))

        order = await OrderService(self.db).get_order(order_id, lock=True)
        if order.status != "waiting":
            raise ValueError("Order is not in waiting status")
        if order.preparation_block_reason:
            raise HTTPException(status_code=409, detail=order.preparation_block_reason)
        if await self.order_repo.get_preparing_count() >= settings.STOVES:
            raise HTTPException(status_code=409, detail="Kitchen at capacity")
        if await self.order_repo.first_eligible_waiting_id() != order_id:
            raise HTTPException(status_code=409, detail="Start the first eligible order in the queue")

        order = await self.order_repo.update(order_id, status="preparing")
        order_event(self.db, order, staff_id=staff_id, previous_status="waiting")
        return order

    async def update_order_status(self, order_id: UUID, status: str, staff_id: UUID, *, allow_fulfillment=False):
        order = await OrderService(self.db).get_order(order_id, lock=True)
        previous_status = order.status
        next_status = {"preparing": "cooked", "cooked": "ready"}.get(previous_status)
        if allow_fulfillment:
            if order.status == "ready":
                next_status = "picked_up" if order.pickup_delivery == "pickup" else "out_for_delivery"
            elif order.status == "out_for_delivery":
                next_status = "delivered"
        if status != next_status:
            raise ValueError(f"Invalid status transition from {order.status} to {status}")
        order = await self.order_repo.update(order_id, status=status)
        order_event(self.db, order, staff_id=staff_id, previous_status=previous_status)
        return order
