"""Cash payment API routes."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from dhaba.backend.api.deps import AdminUser, CurrentUser, CustomerUser, DbDep
from dhaba.backend.schemas.payment import PaymentResponse, PaymentCreate
from dhaba.backend.services.payment import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(payment_data: PaymentCreate, db: DbDep, customer: CustomerUser):
    try:
        return await PaymentService(db).create_payment(
            order_id=payment_data.order_id, method=payment_data.method,
            amount_cents=payment_data.amount_cents, customer_id=customer.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/verify/{payment_id}", response_model=PaymentResponse)
async def verify_payment(payment_id: UUID, db: DbDep, admin: AdminUser):
    try:
        return await PaymentService(db).verify_payment(payment_id, verified_by=admin.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/order/{order_id}", response_model=PaymentResponse)
async def get_payment_by_order(order_id: UUID, db: DbDep, user: CurrentUser):
    if user.role not in {"customer", "admin"}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return await PaymentService(db).get_payment_by_order(
        order_id, user.id if user.role == "customer" else None,
    )
