"""Menu service - food, category, customization management."""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.repositories.food import FoodRepository
from dhaba.backend.repositories.category import CategoryRepository
from dhaba.backend.repositories.customization import CustomizationRepository
from dhaba.backend.models.food import Food
from dhaba.backend.models.category import Category
from dhaba.backend.models.customization import Customization


class MenuService:
    """Menu management business logic service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.food_repo = FoodRepository(db)
        self.category_repo = CategoryRepository(db)
        self.customization_repo = CustomizationRepository(db)

    async def get_menu(self, category_id: UUID | None = None, available_only: bool = True):
        """Get all food items with optional category filter."""
        foods = await self.food_repo.get_all(
            category_id=category_id, available_only=available_only
        )
        return foods

    async def get_food(self, food_id: UUID):
        """Get a single food item with customizations."""
        food = await self.food_repo.get_by_id(food_id)
        return food if food and not food.is_soft_deleted and food.category.is_active else None

    async def create_food(self, food_data: dict, customizations: list[dict]):
        """Create a new food item with customizations."""
        food = Food(**food_data, customizations=[Customization(**data) for data in customizations])
        return await self.food_repo.create(food)

    async def update_food(self, food_id: UUID, update_data: dict):
        """Update food item details."""
        return await self.food_repo.update(food_id, **update_data)

    async def soft_delete_food(self, food_id: UUID):
        """Soft delete a food item (preserves order history)."""
        return await self.food_repo.soft_delete(food_id)

    async def create_category(self, category_data: dict):
        """Create a new menu category."""
        category = Category(**category_data, foods=[])
        return await self.category_repo.create(category)

    async def get_categories(self, available_only: bool = True):
        """Get all categories."""
        return await self.category_repo.get_all(available_only=available_only)
