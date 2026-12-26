"""FIFO kitchen operations on committed order state."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.core.config import settings
from dhaba.backend.repositories.order import OrderRepository
from dhaba.backend.services.order import OrderService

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

    async def start_preparing(self, order_id: UUID):
        if self.db.get_bind().dialect.name == "postgresql":
            await self.db.execute(select(func.pg_advisory_xact_lock(_KITCHEN_START_LOCK)))

        order = await OrderService(self.db).get_order(order_id, lock=True)
        if order.status != "waiting":
            raise ValueError("Order is not in waiting status")
        if await self.order_repo.get_preparing_count() >= settings.STOVES:
            raise HTTPException(status_code=409, detail="Kitchen at capacity")
        waiting = await self.order_repo.get_waiting_orders()
        if not waiting or waiting[0].id != order_id:
            raise HTTPException(status_code=409, detail="Start the first order in the queue")

        return await self.order_repo.update(order_id, status="preparing")

    async def update_order_status(self, order_id: UUID, status: str, *, allow_fulfillment=False):
        order = await OrderService(self.db).get_order(order_id, lock=True)
        next_status = {"preparing": "cooked", "cooked": "ready"}.get(order.status)
        if allow_fulfillment:
            if order.status == "ready":
                next_status = "picked_up" if order.pickup_delivery == "pickup" else "out_for_delivery"
            elif order.status == "out_for_delivery":
                next_status = "delivered"
        if status != next_status:
            raise ValueError(f"Invalid status transition from {order.status} to {status}")
        return await self.order_repo.update(order_id, status=status)
