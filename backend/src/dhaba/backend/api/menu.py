"""Menu API routes."""

from uuid import UUID
from fastapi import APIRouter, HTTPException, Query, status

from dhaba.backend.api.deps import DbDep, AdminUser
from dhaba.backend.services.menu import MenuService
from dhaba.backend.models.audit_log import AuditLog
from dhaba.backend.models.customization import Customization
from dhaba.backend.repositories.food import FoodRepository
from dhaba.backend.schemas.menu import (
    AdminFoodResponse,
    CustomizationCreate,
    CustomizationResponse,
    CustomizationUpdate,
    FoodCreate,
    FoodResponse,
    CategoryCreate,
    CategoryResponse,
    FoodUpdate,
)

router = APIRouter(prefix="/menu", tags=["menu"])
admin_router = APIRouter(prefix="/admin/menu", tags=["menu"])


@router.get("/categories", response_model=list[CategoryResponse])
async def get_categories(db: DbDep, available_only: bool = True):
    """Get all menu categories."""
    service = MenuService(db)
    return await service.get_categories(available_only)


@router.post("/categories", response_model=CategoryResponse, status_code=201)
@admin_router.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(data: CategoryCreate, db: DbDep, admin: AdminUser):
    category = await MenuService(db).create_category(data.model_dump())
    db.add(AuditLog(user_id=admin.id, action="category_created", target_table="categories", target_id=category.id))
    return category


@admin_router.get("/categories", response_model=list[CategoryResponse])
async def list_admin_categories(db: DbDep, admin: AdminUser):
    return await MenuService(db).category_repo.get_all(available_only=False, include_inactive=True)


@admin_router.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(category_id: UUID, data: CategoryCreate, db: DbDep, admin: AdminUser):
    category = await MenuService(db).category_repo.get_by_id(category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    for field, value in data.model_dump().items():
        setattr(category, field, value)
    db.add(AuditLog(user_id=admin.id, action="category_updated", target_table="categories", target_id=category_id))
    await db.flush()
    await db.refresh(category, attribute_names=["foods"])
    return category


@router.get("/foods", response_model=list[FoodResponse])
async def get_foods(
    db: DbDep,
    category_id: UUID | None = None,
    available_only: bool = True,
    search: str | None = Query(default=None, max_length=100),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
):
    """Get food items with optional filtering."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail="Minimum price cannot exceed maximum price")
    return await FoodRepository(db).get_all(category_id=category_id, available_only=available_only,
                                           search=search, min_price=min_price, max_price=max_price,
                                           skip=skip, limit=limit)


@router.get("/foods/{food_id}", response_model=FoodResponse)
async def get_food(food_id: UUID, db: DbDep):
    """Get a single food item with customizations."""
    service = MenuService(db)
    food = await service.get_food(food_id)
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")
    return food


@router.post("/foods", response_model=FoodResponse, status_code=status.HTTP_201_CREATED)
@admin_router.post("/foods", response_model=AdminFoodResponse, status_code=status.HTTP_201_CREATED)
async def create_food(food_data: FoodCreate, db: DbDep, admin: AdminUser):
    """Create a new food item (admin only)."""
    service = MenuService(db)
    if not await service.category_repo.get_by_id(food_data.category_id):
        raise HTTPException(status_code=404, detail="Category not found")
    food = await service.create_food(
        food_data.model_dump(exclude={"customizations"}),
        [option.model_dump() for option in food_data.customizations],
    )
    db.add(AuditLog(user_id=admin.id, action="food_created", target_table="foods", target_id=food.id))
    return food


@router.put("/foods/{food_id}", response_model=FoodResponse)
@admin_router.put("/foods/{food_id}", response_model=AdminFoodResponse)
async def update_food(
    food_id: UUID, update_data: FoodUpdate, db: DbDep, admin: AdminUser
):
    """Update food item (admin only)."""
    service = MenuService(db)
    if update_data.category_id and not await service.category_repo.get_by_id(update_data.category_id):
        raise HTTPException(status_code=404, detail="Category not found")
    food = await service.update_food(
        food_id, {key: value for key, value in update_data.model_dump(exclude_unset=True).items()
                  if value is not None or key == "description"}
    )
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")
    db.add(AuditLog(user_id=admin.id, action="food_updated", target_table="foods", target_id=food.id))
    return food


@router.delete("/foods/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
@admin_router.delete("/foods/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_food(food_id: UUID, db: DbDep, admin: AdminUser):
    """Soft delete a food item (admin only)."""
    service = MenuService(db)
    if not await service.soft_delete_food(food_id):
        raise HTTPException(status_code=404, detail="Food not found")
    db.add(AuditLog(user_id=admin.id, action="food_soft_deleted", target_table="foods", target_id=food_id))


@admin_router.get("/foods", response_model=list[AdminFoodResponse])
async def list_admin_foods(db: DbDep, admin: AdminUser):
    return await FoodRepository(db).get_all(available_only=False, include_soft_deleted=True, active_categories_only=False)


@admin_router.post("/foods/{food_id}/customizations", response_model=CustomizationResponse, status_code=201)
async def add_customization(food_id: UUID, data: CustomizationCreate, db: DbDep, admin: AdminUser):
    food = await FoodRepository(db).get_by_id(food_id, lock=True)
    if not food or food.is_soft_deleted:
        raise HTTPException(status_code=404, detail="Food not found")
    if len(food.active_customizations) >= 40:
        raise HTTPException(status_code=409, detail="A food item can have at most 40 active customizations")
    option = await MenuService(db).customization_repo.create(Customization(food_id=food_id, **data.model_dump()))
    db.add(AuditLog(user_id=admin.id, action="customization_created", target_table="customizations", target_id=option.id))
    return option


@admin_router.put("/foods/{food_id}/customizations/{option_id}", response_model=CustomizationResponse)
async def update_customization(food_id: UUID, option_id: UUID, data: CustomizationUpdate, db: DbDep, admin: AdminUser):
    food = await FoodRepository(db).get_by_id(food_id, lock=True)
    option = next((row for row in food.customizations if row.id == option_id), None) if food else None
    if option is None:
        raise HTTPException(status_code=404, detail="Customization not found")
    if data.is_active and not option.is_active and len(food.active_customizations) >= 40:
        raise HTTPException(status_code=409, detail="A food item can have at most 40 active customizations")
    for field, value in data.model_dump().items():
        setattr(option, field, value)
    db.add(AuditLog(user_id=admin.id, action="customization_updated", target_table="customizations", target_id=option_id))
    await db.flush()
    return option
