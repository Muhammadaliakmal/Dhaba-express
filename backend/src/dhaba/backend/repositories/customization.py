"""Customization repository for data access operations."""

from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.customization import Customization


class CustomizationRepository:
    """Repository for Customization model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_food(self, food_id: UUID) -> list[Customization]:
        result = await self.db.execute(
            select(Customization).where(Customization.food_id == food_id)
        )
        return list(result.scalars().all())

    async def create(self, customization: Customization) -> Customization:
        self.db.add(customization)
        await self.db.flush()
        await self.db.refresh(customization)
        return customization