"""Inventory API routes."""

from uuid import UUID
from fastapi import APIRouter, HTTPException, status

from dhaba.backend.api.deps import DbDep, AdminUser
from dhaba.backend.services.inventory import InventoryService
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.ingredient import Ingredient
from dhaba.backend.models.recipe import Recipe
from dhaba.backend.repositories.food import FoodRepository
from dhaba.backend.services.inbox import low_stock_event
from dhaba.backend.schemas.inventory import (
    IngredientCreate,
    IngredientUpdate,
    IngredientResponse,
    RecipeSet,
    RecipeSetCreate,
    RecipeResponse,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])
admin_router = APIRouter(prefix="/admin", tags=["inventory"])


@router.get("/ingredients", response_model=list[IngredientResponse])
@admin_router.get("/ingredients", response_model=list[IngredientResponse])
async def get_ingredients(db: DbDep, admin: AdminUser, low_stock_only: bool = False):
    """Get all ingredients with optional low-stock filter."""
    service = InventoryService(db)
    return await service.get_ingredients(low_stock_only=low_stock_only)


@router.post("/ingredients", response_model=IngredientResponse, status_code=201)
@admin_router.post("/ingredients", response_model=IngredientResponse, status_code=201)
async def create_ingredient(data: IngredientCreate, db: DbDep, admin: AdminUser):
    ingredient = await InventoryService(db).ingredient_repo.create(Ingredient(**data.model_dump()))
    await low_stock_event(db, ingredient, previously_low=False)
    db.add(AuditLog(user_id=admin.id, action="ingredient_created", target_table="ingredients", target_id=ingredient.id))
    return ingredient


@router.put("/ingredients/{ingredient_id}", response_model=IngredientResponse)
@admin_router.put("/ingredients/{ingredient_id}", response_model=IngredientResponse)
async def update_ingredient(
    ingredient_id: UUID, update_data: IngredientUpdate, db: DbDep, admin: AdminUser
):
    """Update ingredient stock levels."""
    service = InventoryService(db)
    ingredient = await service.update_ingredient(
        ingredient_id, update_data.model_dump(exclude_none=True)
    )
    if not ingredient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")
    db.add(AuditLog(user_id=admin.id, action="ingredient_updated", target_table="ingredients", target_id=ingredient_id))
    return ingredient


@router.get("/ingredients/low-stock", response_model=list[IngredientResponse])
async def get_low_stock_alerts(db: DbDep, admin: AdminUser):
    """Get low-stock ingredient alerts."""
    service = InventoryService(db)
    return await service.get_low_stock_alerts()


@router.post("/recipes", response_model=list[RecipeResponse], status_code=status.HTTP_201_CREATED)
async def create_recipes(data: RecipeSetCreate, db: DbDep, admin: AdminUser):
    return await update_recipes(data.food_id, data, db, admin)


@admin_router.get("/recipes", response_model=list[RecipeResponse])
async def list_recipes(db: DbDep, admin: AdminUser):
    return await InventoryService(db).recipe_repo.get_all()


@router.put("/recipes/{food_id}", response_model=list[RecipeResponse])
@admin_router.put("/recipes/{food_id}", response_model=list[RecipeResponse])
async def update_recipes(food_id: UUID, data: RecipeSet, db: DbDep, admin: AdminUser):
    if not await FoodRepository(db).get_by_id(food_id, lock=True):
        raise HTTPException(status_code=404, detail="Food not found")
    service = InventoryService(db)
    ids = {row.ingredient_id for row in data.ingredients}
    if len(ids) != len(data.ingredients):
        raise HTTPException(status_code=400, detail="Duplicate recipe ingredient")
    for ingredient_id in sorted(ids):
        if not await service.ingredient_repo.get_by_id(ingredient_id, lock=True):
            raise HTTPException(status_code=404, detail="Ingredient not found")
    recipes = [Recipe(food_id=food_id, **row.model_dump()) for row in data.ingredients]
    await service.recipe_repo.update_by_food(food_id, recipes)
    db.add(AuditLog(user_id=admin.id, action="recipe_updated", target_table="foods", target_id=food_id))
    return await service.recipe_repo.get_by_food(food_id)


@router.get("/recipes/{food_id}", response_model=list[RecipeResponse])
@admin_router.get("/recipes/{food_id}", response_model=list[RecipeResponse])
async def get_recipes(food_id: UUID, db: DbDep, admin: AdminUser):
    """Get recipes for a food item."""
    return await InventoryService(db).recipe_repo.get_by_food(food_id)
