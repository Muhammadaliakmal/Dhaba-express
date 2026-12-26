"""One verified review per completed restaurant order."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from dhaba.backend.core.database import Base
from dhaba.backend.models.base import UUIDMixin


class Review(UUIDMixin, Base):
    __tablename__ = "reviews"

    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), nullable=False)
    customer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    rating: Mapped[int] = mapped_column(nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="visible", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("order_id", name="uq_review_order"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),
        CheckConstraint("status IN ('visible', 'hidden', 'removed')", name="ck_review_status"),
    )
