"""Order model with status lifecycle."""

import uuid
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dhaba.backend.core.database import Base
from dhaba.backend.models.base import TimestampMixin, UUIDMixin


class Order(TimestampMixin, UUIDMixin, Base):
    """Customer order placed through the system."""

    __tablename__ = "orders"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="placed", nullable=False, index=True)
    total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    subtotal_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    tax_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    delivery_fee_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pickup_delivery: Mapped[str] = mapped_column(
        String(10), nullable=False  # pickup, delivery
    )
    delivery_address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    delivery_distance_km: Mapped[float | None] = mapped_column(nullable=True)
    portion_size: Mapped[str] = mapped_column(String(10), default="regular", nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingredient_reservation: Mapped[dict[str, int] | None] = mapped_column(JSON, nullable=True)
    tax_basis_points: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "total_cents >= subtotal_cents + tax_cents + delivery_fee_cents",
            name="check_total_covers_components",
        ),
        CheckConstraint(
            "portion_size IN ('regular', 'large', 'family')",
            name="check_valid_portion_size",
        ),
        CheckConstraint(
            "pickup_delivery IN ('pickup', 'delivery')",
            name="check_valid_delivery_type",
        ),
        CheckConstraint(
            "status IN ('placed', 'confirmed', 'waiting', 'preparing', 'cooked', 'ready', "
            "'out_for_delivery', 'delivered', 'picked_up', 'cancelled', 'rejected')",
            name="check_valid_status",
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="orders")
    order_items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan", lazy="selectin"
    )
    payment: Mapped["Payment | None"] = relationship(
        "Payment", back_populates="order", uselist=False, cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def payment_status(self) -> str | None:
        return self.payment.status if self.payment else None

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, status={self.status}, total={self.total_cents})>"
