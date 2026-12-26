"""Food item model with availability and soft delete."""

import uuid
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dhaba.backend.core.database import Base
from dhaba.backend.models.base import TimestampMixin, UUIDMixin


class Food(TimestampMixin, UUIDMixin, Base):
    """Menu item (dish) available for ordering."""

    __tablename__ = "foods"

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # cents
    cook_seconds: Mapped[float] = mapped_column(nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_soft_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (CheckConstraint("price > 0", name="check_positive_price"),)

    # Relationships
    category: Mapped["Category"] = relationship("Category", back_populates="foods", lazy="joined")
    customizations: Mapped[list["Customization"]] = relationship(
        "Customization", back_populates="food", cascade="all, delete-orphan", lazy="selectin"
    )
    order_items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="food", cascade="all, delete-orphan"
    )
    recipes: Mapped[list["Recipe"]] = relationship(
        "Recipe", back_populates="food", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Food(name={self.name}, price={self.price})>"
