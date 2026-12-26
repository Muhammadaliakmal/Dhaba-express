"""Inventory-related schemas."""

from uuid import UUID
from pydantic import AliasChoices, BaseModel, Field
from typing import Optional


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    unit: str = Field(min_length=1, max_length=20)
    current_stock: int = Field(default=0, ge=0)
    minimum_stock: int = Field(default=0, ge=0)
    is_active: bool = True


class IngredientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    current_stock: Optional[int] = Field(default=None, ge=0)
    minimum_stock: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class IngredientResponse(BaseModel):
    id: UUID
    name: str
    unit: str
    current_stock: int
    minimum_stock: int
    is_active: bool

    model_config = {"from_attributes": True}


class RecipeCreate(BaseModel):
    ingredient_id: UUID
    base_quantity: int = Field(gt=0)
    adjust_per_portion: int = Field(ge=0)
    adjust_per_customization: int = Field(ge=0)


class RecipeSet(BaseModel):
    ingredients: list[RecipeCreate] = Field(min_length=1, max_length=100, validation_alias=AliasChoices("recipes", "ingredients"))


class RecipeSetCreate(RecipeSet):
    food_id: UUID


class RecipeUpdate(BaseModel):
    base_quantity: Optional[int] = None
    adjust_per_portion: Optional[int] = None
    adjust_per_customization: Optional[int] = None


class RecipeResponse(BaseModel):
    id: UUID
    food_id: UUID
    ingredient_id: UUID
    base_quantity: int
    adjust_per_portion: int
    adjust_per_customization: int

    model_config = {"from_attributes": True}


class RecipeItemResponse(BaseModel):
    ingredient_id: str
    ingredient_name: str
    unit: str
    base_quantity: int
    adjust_per_portion: int
    adjust_per_customization: int

    model_config = {"from_attributes": True}
