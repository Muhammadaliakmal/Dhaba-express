"""Category repository for data access operations."""

from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from dhaba.backend.models.category import Category
from dhaba.backend.models.food import Food


class CategoryRepository:
    """Repository for Category model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self, available_only: bool = True, skip: int = 0, limit: int = 100,
                      include_inactive: bool = False) -> list[Category]:
        foods = Category.foods.and_(Food.is_soft_deleted.is_(False))
        if available_only:
            foods = foods.and_(Food.is_available.is_(True))
        query = select(Category).options(selectinload(foods)).order_by(Category.name).offset(skip).limit(limit)
        if not include_inactive:
            query = query.where(Category.is_active.is_(True))
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create(self, category: Category) -> Category:
        self.db.add(category)
        await self.db.flush()
        await self.db.refresh(category, attribute_names=["foods"])
        return category

    async def get_by_id(self, category_id: UUID) -> Category | None:
        result = await self.db.execute(
            select(Category).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()
