"""Delivery zone configuration model."""

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from dhaba.backend.core.database import Base
from dhaba.backend.models.base import TimestampMixin, UUIDMixin


class DeliveryZone(TimestampMixin, UUIDMixin, Base):
    """Administratively configured delivery area with pricing."""

    __tablename__ = "delivery_zones"

    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    max_distance_km: Mapped[float] = mapped_column(nullable=False)
    rate_per_km: Mapped[int] = mapped_column(Integer, nullable=False)  # cents per km
    min_fee_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # minimum fee
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("max_distance_km > 0", name="check_positive_max_distance"),
        CheckConstraint("rate_per_km > 0", name="check_positive_rate_per_km"),
        CheckConstraint("min_fee_cents >= 0", name="check_non_negative_min_fee"),
    )

    def __repr__(self) -> str:
        return f"<DeliveryZone(name={self.name}, max_distance={self.max_distance_km})>"