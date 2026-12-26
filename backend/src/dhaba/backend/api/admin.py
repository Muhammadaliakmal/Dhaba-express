"""Admin API routes."""

from datetime import date
from uuid import UUID
from fastapi import APIRouter, HTTPException, status

from dhaba.backend.api.deps import DbDep, AdminUser
from dhaba.backend.services.admin import AdminService
from dhaba.backend.schemas.auth import UserResponse
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.repositories.order import OrderRepository
from dhaba.backend.schemas.order import OrderResponse, OrderStatusUpdate
from dhaba.backend.services.kitchen import KitchenService
from dhaba.backend.services.order import OrderService
from sqlalchemy.exc import IntegrityError
from dhaba.backend.schemas.admin import (
    DashboardStats,
    StaffCreate,
    TaxConfig,
    TaxResponse,
    ReportResponse,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/orders", response_model=list[OrderResponse])
async def list_orders(db: DbDep, admin: AdminUser, status: str | None = None):
    return await OrderRepository(db).get_all(status=status)


@router.put("/orders/{order_id}/status", response_model=OrderResponse)
async def update_order_status(order_id: UUID, data: OrderStatusUpdate, db: DbDep, admin: AdminUser):
    try:
        if data.status in {"cancelled", "rejected"}:
            order = await OrderService(db).cancel_order(order_id, None, outcome=data.status)
        elif data.status == "preparing":
            order = await KitchenService(db).start_preparing(order_id)
        else:
            order = await KitchenService(db).update_order_status(order_id, data.status, allow_fulfillment=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.add(AuditLog(user_id=admin.id, action="order_status_updated", target_table="orders",
                    target_id=order_id, details={"status": order.status}))
    return order


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: DbDep, admin: AdminUser):
    """Get key statistics for admin dashboard."""
    service = AdminService(db)
    return await service.get_dashboard_stats()


@router.post("/staff", status_code=status.HTTP_201_CREATED)
async def create_staff(staff_data: StaffCreate, db: DbDep, admin: AdminUser):
    """Create a new staff account (admin only)."""
    service = AdminService(db)
    try:
        staff = await service.create_staff(**staff_data.model_dump())
    except IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Username or email already registered") from exc
    db.add(AuditLog(user_id=admin.id, action="staff_created", target_table="users", target_id=staff.id))
    return {"id": str(staff.id), "username": staff.username, "role": staff.role}


@router.get("/staff", response_model=list[UserResponse])
async def get_staff(db: DbDep, admin: AdminUser):
    """Get all staff accounts."""
    service = AdminService(db)
    return await service.get_staff()


@router.delete("/staff/{staff_id}")
async def deactivate_staff(staff_id: UUID, db: DbDep, admin: AdminUser):
    """Deactivate a staff account (admin only)."""
    service = AdminService(db)
    staff = await service.deactivate_staff(staff_id)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    db.add(AuditLog(user_id=admin.id, action="staff_deactivated", target_table="users", target_id=staff.id))
    return {"status": "deactivated"}


@router.get("/taxes", response_model=TaxResponse)
async def get_tax_config(db: DbDep, admin: AdminUser):
    """Get current tax configuration."""
    service = AdminService(db)
    return await service.get_tax_config()


@router.put("/taxes", response_model=TaxResponse)
async def update_tax_config(tax_data: TaxConfig, db: DbDep, admin: AdminUser):
    """Update tax percentage (admin only)."""
    service = AdminService(db)
    return await service.update_tax_config(tax_data.tax_percentage)


@router.get("/reports", response_model=ReportResponse)
async def generate_report(
    db: DbDep,
    admin: AdminUser,
    format: str = "json",
    date_from: date | None = None,
    date_to: date | None = None,
):
    """Generate reports (JSON mandatory, PDF/Excel optional)."""
    if format not in {"json", "pdf", "excel"} or (date_from and date_to and date_to < date_from):
        raise HTTPException(status_code=400, detail="Invalid report format or date range")
    service = AdminService(db)
    return await service.generate_report(
        format=format, date_from=date_from, date_to=date_to
    )
