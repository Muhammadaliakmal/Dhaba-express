"""Scoped operational work for staff, with administrator-managed assignments."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.api.deps import AdminUser, DbDep, StaffUser
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.operational_task import OperationalTask, TASK_ORDER_STATES
from dhaba.backend.models.order import Order
from dhaba.backend.models.user import User
from dhaba.backend.repositories.order import OrderRepository
from dhaba.backend.schemas.order import OrderResponse

router = APIRouter(tags=["staff operations"])


class TaskResponse(BaseModel):
    id: UUID
    assignee_id: UUID
    kind: Literal["pickup_handoff", "dispatch", "delivery_confirmation"]
    status: Literal["assigned", "in_progress", "completed"]
    actionable: bool
    created_at: datetime
    updated_at: datetime
    order: OrderResponse

    model_config = {"from_attributes": True}


class TaskAssignment(BaseModel):
    order_id: UUID
    assignee_id: UUID


class TaskUpdate(BaseModel):
    status: Literal["in_progress", "completed"]


def task_audit(task: OperationalTask, actor: UUID, action: str, **details) -> AuditLog:
    return AuditLog(user_id=actor, target_id=task.id, target_table="operational_tasks", action=action,
                    details={"order_id": str(task.order_id), "kind": task.kind, **details})


@router.get("/admin/tasks", response_model=list[TaskResponse])
async def admin_tasks(db: DbDep, admin: AdminUser, offset: int = Query(0, ge=0)):
    query = select(OperationalTask).order_by(OperationalTask.updated_at.desc(), OperationalTask.id)
    return (await db.scalars(query.offset(offset).limit(50))).all()


@router.post("/admin/tasks", response_model=TaskResponse)
async def assign_task(data: TaskAssignment, db: DbDep, admin: AdminUser):
    order = await OrderRepository(db).get_by_id(data.order_id, lock=True)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status == "ready":
        kind = "pickup_handoff" if order.pickup_delivery == "pickup" else "dispatch"
    elif order.status == "out_for_delivery":
        kind = "delivery_confirmation"
    else:
        raise HTTPException(status_code=409, detail="Assign work to an order that is ready or out for delivery")

    assignee = await db.scalar(select(User).where(
        User.id == data.assignee_id, User.role == "staff", User.is_active,
    ).with_for_update())
    if assignee is None:
        raise HTTPException(status_code=422, detail="Choose an active service staff account")

    task = await db.scalar(select(OperationalTask).where(
        OperationalTask.order_id == order.id, OperationalTask.kind == kind,
    ).with_for_update())
    previous = str(task.assignee_id) if task else None
    if task is None:
        task = OperationalTask(order=order, kind=kind, assignee_id=assignee.id, status="assigned")
        db.add(task)
    elif task.assignee_id == assignee.id:
        return task
    elif task.status == "completed":
        raise HTTPException(status_code=409, detail="This task has already been completed")
    else:
        task.assignee_id = assignee.id
        task.status = "assigned"
    await db.flush()
    await db.refresh(task, ["updated_at"])
    db.add(task_audit(task, admin.id, "task_assigned", assignee_id=str(assignee.id), previous_assignee_id=previous))
    return task


@router.get("/staff/tasks", response_model=list[TaskResponse])
async def staff_tasks(db: DbDep, staff: StaffUser, history: bool = False, offset: int = Query(0, ge=0)):
    actionable = and_(OperationalTask.status != "completed", or_(*[
        and_(OperationalTask.kind == kind, Order.status == status) for kind, status in TASK_ORDER_STATES.items()
    ]))
    ordering = OperationalTask.updated_at.desc() if history else OperationalTask.created_at
    query = select(OperationalTask).join(OperationalTask.order).where(
        OperationalTask.assignee_id == staff.id, ~actionable if history else actionable,
    ).order_by(ordering, OperationalTask.id)
    return (await db.scalars(query.offset(offset).limit(50))).all()


async def owned_task(db: AsyncSession, task_id: UUID, staff: User, *, lock: bool = False) -> OperationalTask:
    query = select(OperationalTask).where(OperationalTask.id == task_id, OperationalTask.assignee_id == staff.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    task = await db.scalar(query)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/staff/tasks/{task_id}", response_model=TaskResponse)
async def staff_task(task_id: UUID, db: DbDep, staff: StaffUser):
    return await owned_task(db, task_id, staff)


@router.put("/staff/tasks/{task_id}/status", response_model=TaskResponse)
async def update_task(task_id: UUID, data: TaskUpdate, db: DbDep, staff: StaffUser):
    task = await owned_task(db, task_id, staff)
    # Keep the lock order identical to assignment and serialize against order fulfillment.
    await OrderRepository(db).get_by_id(task.order_id, lock=True)
    task = await owned_task(db, task_id, staff, lock=True)
    if task.status == data.status:
        return task
    next_status = {"assigned": "in_progress", "in_progress": "completed"}.get(task.status)
    if not task.actionable or data.status != next_status:
        raise HTTPException(status_code=409, detail="This task can no longer move to that status")
    previous_status = task.status
    task.status = data.status
    await db.flush()
    await db.refresh(task, ["updated_at"])
    db.add(task_audit(task, staff.id, "task_status_updated", before=previous_status, status=task.status))
    return task
