"""Inventory service - ingredient management, stock deduction, low-stock alerts."""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.repositories.ingredient import IngredientRepository
from dhaba.backend.repositories.recipe import RecipeRepository
from dhaba.backend.models.ingredient import Ingredient


class InventoryService:
    """Inventory business logic service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.ingredient_repo = IngredientRepository(db)
        self.recipe_repo = RecipeRepository(db)

    async def get_ingredients(self, low_stock_only: bool = False):
        """Get all ingredients, optionally filtered by low stock."""
        return await self.ingredient_repo.get_all(low_stock_only=low_stock_only)

    async def update_ingredient(self, ingredient_id: UUID, update_data: dict):
        """Update ingredient stock levels."""
        return await self.ingredient_repo.update(ingredient_id, **update_data)

    async def get_low_stock_alerts(self):
        """Get ingredients below minimum stock threshold."""
        return await self.ingredient_repo.get_all(low_stock_only=True)

    async def check_availability(self, ingredient_id: UUID, needed_qty: int) -> bool:
        """Check if sufficient ingredient stock is available."""
        ingredient = await self.ingredient_repo.get_by_id(ingredient_id)
        if not ingredient:
            return False
        return ingredient.current_stock >= needed_qty

    async def deduct_ingredients(self, deductions: list[dict]):
        """Transactionally deduct ingredients for an order."""
        for deduction in deductions:
            ingredient = await self.ingredient_repo.get_by_id(deduction["ingredient_id"])
            if ingredient:
                ingredient.current_stock -= deduction["quantity"]

    async def restore_ingredients(self, deductions: list[dict]):
        """Restore ingredients for cancelled orders."""
        for deduction in deductions:
            ingredient = await self.ingredient_repo.get_by_id(deduction["ingredient_id"])
            if ingredient:
                ingredient.current_stock += deduction["quantity"]