"""Persistent checkout tax configuration."""

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from dhaba.backend.core.database import Base


class TaxConfiguration(Base):
    __tablename__ = "tax_configuration"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    basis_points: Mapped[int] = mapped_column()

    __table_args__ = (
        CheckConstraint("id = 1", name="check_tax_singleton"),
        CheckConstraint("basis_points BETWEEN 0 AND 10000", name="check_tax_basis_points"),
    )
