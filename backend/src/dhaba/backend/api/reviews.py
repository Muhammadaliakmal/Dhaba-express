"""Verified customer reviews and admin moderation."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select

from dhaba.backend.api.deps import AdminUser, CustomerUser, DbDep
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.review import Review
from dhaba.backend.services.order import OrderService

router = APIRouter(tags=["reviews"])
ReviewStatus = Literal["visible", "hidden", "removed"]


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""


class ReviewResponse(BaseModel):
    id: UUID
    order_id: UUID
    rating: int
    comment: str
    status: ReviewStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class PublicReview(BaseModel):
    rating: int
    comment: str
    created_at: datetime


@router.get("/menu/reviews", response_model=list[PublicReview])
async def public_reviews(db: DbDep, offset: int = Query(0, ge=0)):
    rows = await db.execute(select(Review.rating, Review.comment, Review.created_at)
                            .where(Review.status == "visible")
                            .order_by(Review.created_at.desc(), Review.id).offset(offset).limit(25))
    return rows.mappings().all()


class Moderation(BaseModel):
    status: ReviewStatus


@router.get("/reviews", response_model=list[ReviewResponse])
async def customer_reviews(db: DbDep, customer: CustomerUser):
    return (await db.scalars(
        select(Review).where(Review.customer_id == customer.id).order_by(Review.created_at.desc()),
    )).all()


@router.post("/orders/{order_id}/review", response_model=ReviewResponse, status_code=201)
async def submit_review(order_id: UUID, data: ReviewCreate, db: DbDep, customer: CustomerUser):
    order = await OrderService(db).get_order(order_id, customer.id, lock=True)
    if order.status not in {"delivered", "picked_up"}:
        raise HTTPException(status_code=409, detail="Only completed orders can be reviewed")
    if await db.scalar(select(Review.id).where(Review.order_id == order.id)):
        raise HTTPException(status_code=409, detail="This order already has a review")
    review = Review(order_id=order.id, customer_id=customer.id, **data.model_dump())
    db.add(review)
    await db.flush()
    return review


@router.get("/admin/reviews", response_model=list[ReviewResponse])
async def moderation_queue(db: DbDep, admin: AdminUser,
                           status: ReviewStatus | None = None, offset: int = Query(0, ge=0)):
    query = select(Review).order_by(Review.created_at.desc(), Review.id).offset(offset).limit(100)
    if status:
        query = query.where(Review.status == status)
    return (await db.scalars(query)).all()


@router.put("/admin/reviews/{review_id}", response_model=ReviewResponse)
async def moderate_review(review_id: UUID, data: Moderation, db: DbDep, admin: AdminUser):
    review = await db.get(Review, review_id, with_for_update=True)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    if review.status == "removed" and data.status != "removed":
        raise HTTPException(status_code=409, detail="Removed reviews cannot be republished")
    if review.status != data.status:
        db.add(AuditLog(user_id=admin.id, target_id=review.id, target_table="reviews",
                        action="review_moderated", details={"before": review.status, "after": data.status}))
        review.status = data.status
        await db.flush()
    return review
