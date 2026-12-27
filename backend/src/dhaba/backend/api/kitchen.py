"""Kitchen API routes."""

from uuid import UUID

from fastapi import APIRouter, HTTPException

from dhaba.backend.api.deps import DbDep, KitchenUser
from dhaba.backend.schemas.order import KitchenBoard, KitchenOrderResponse, OrderStatusUpdate
from dhaba.backend.services.kitchen import KitchenService
from dhaba.backend.repositories.order import OrderRepository

router = APIRouter(prefix="/kitchen", tags=["kitchen"])


@router.get("/board", response_model=KitchenBoard)
async def get_board(db: DbDep, kitchen: KitchenUser):
    return await KitchenService(db).get_board()


@router.get("/queue", response_model=list[KitchenOrderResponse])
async def get_waiting_queue(db: DbDep, kitchen: KitchenUser):
    return await KitchenService(db).get_waiting_queue()


@router.get("/active", response_model=list[KitchenOrderResponse])
async def get_active_orders(db: DbDep, kitchen: KitchenUser):
    repository = OrderRepository(db)
    return await repository.get_all(status="preparing") + await repository.get_all(status="cooked")


@router.get("/status")
async def get_kitchen_status(db: DbDep, kitchen: KitchenUser):
    return await KitchenService(db).get_kitchen_status()


@router.post("/orders/{order_id}/start", response_model=KitchenOrderResponse)
async def start_preparing(order_id: UUID, db: DbDep, kitchen: KitchenUser):
    try:
        return await KitchenService(db).start_preparing(order_id, kitchen.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/orders/{order_id}/update-status", response_model=KitchenOrderResponse)
async def update_order_status(
    order_id: UUID, status_data: OrderStatusUpdate, db: DbDep, kitchen: KitchenUser,
):
    try:
        return await KitchenService(db).update_order_status(order_id, status_data.status, kitchen.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
