"""Recipe repository for data access operations."""

from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.recipe import Recipe


class RecipeRepository:
    """Repository for Recipe model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_food(self, food_id: UUID) -> list[Recipe]:
        result = await self.db.execute(
            select(Recipe).where(Recipe.food_id == food_id)
        )
        return list(result.scalars().all())

    async def get_all(self) -> list[Recipe]:
        result = await self.db.scalars(select(Recipe).order_by(Recipe.food_id, Recipe.ingredient_id))
        return list(result.all())

    async def create(self, recipe: Recipe) -> Recipe:
        self.db.add(recipe)
        await self.db.flush()
        await self.db.refresh(recipe)
        return recipe

    async def update_by_food(self, food_id: UUID, recipes: list[Recipe]) -> None:
        """Replace all recipes for a food item."""
        existing = {recipe.ingredient_id: recipe for recipe in await self.get_by_food(food_id)}
        for proposed in recipes:
            current = existing.pop(proposed.ingredient_id, None)
            if current is None:
                self.db.add(proposed)
            else:
                current.base_quantity = proposed.base_quantity
                current.adjust_per_portion = proposed.adjust_per_portion
                current.adjust_per_customization = proposed.adjust_per_customization
        for removed in existing.values():
            await self.db.delete(removed)
        await self.db.flush()
