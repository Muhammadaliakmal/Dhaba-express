"""Food repository for data access operations."""

from uuid import UUID
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.food import Food
from dhaba.backend.models.category import Category


class FoodRepository:
    """Repository for Food model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, food_id: UUID, *, lock: bool = False) -> Food | None:
        query = select(Food).where(Food.id == food_id)
        if lock:
            query = query.with_for_update(of=Food)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        category_id: UUID | None = None,
        available_only: bool = True,
        include_soft_deleted: bool = False,
        active_categories_only: bool = True,
        search: str | None = None,
        min_price: int | None = None,
        max_price: int | None = None,
    ) -> list[Food]:
        query = select(Food)
        conditions = []
        if available_only:
            conditions.append(Food.is_available.is_(True))
        if not include_soft_deleted:
            conditions.append(Food.is_soft_deleted.is_(False))
        if active_categories_only:
            conditions.append(Food.category.has(Category.is_active.is_(True)))
        if category_id:
            conditions.append(Food.category_id == category_id)
        if search:
            conditions.append(or_(Food.name.icontains(search, autoescape=True), Food.description.icontains(search, autoescape=True)))
        if min_price is not None:
            conditions.append(Food.price >= min_price)
        if max_price is not None:
            conditions.append(Food.price <= max_price)
        query = query.where(*conditions).order_by(Food.name, Food.id).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create(self, food: Food) -> Food:
        self.db.add(food)
        await self.db.flush()
        await self.db.refresh(food)
        return food

    async def update(self, food_id: UUID, **kwargs) -> Food | None:
        food = await self.get_by_id(food_id)
        if food:
            for key, value in kwargs.items():
                setattr(food, key, value)
            await self.db.flush()
            await self.db.refresh(food)
        return food

    async def soft_delete(self, food_id: UUID) -> Food | None:
        food = await self.get_by_id(food_id)
        if food:
            food.is_soft_deleted = True
            food.is_available = False
            await self.db.flush()
            await self.db.refresh(food)
        return food
