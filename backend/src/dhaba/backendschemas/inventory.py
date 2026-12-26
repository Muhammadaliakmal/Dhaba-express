"""Inventory-related schemas."""

from pydantic import BaseModel
from typing import Optional


class IngredientCreate(BaseModel):
    name: str
    unit: str
    current_stock: int = 0
    minimum_stock: int = 0
    is_active: bool = True


class IngredientUpdate(BaseModel):
    current_stock: Optional[int] = None
    minimum_stock: Optional[int] = None
    is_active: Optional[bool] = None


class IngredientResponse(BaseModel):
    id: str
    name: str
    unit: str
    current_stock: int
    minimum_stock: int
    is_active: bool

    model_config = {"from_attributes": True}


class RecipeCreate(BaseModel):
    ingredient_id: str
    base_quantity: int
    adjust_per_portion: int
    adjust_per_customization: int


class RecipeUpdate(BaseModel):
    base_quantity: Optional[int] = None
    adjust_per_portion: Optional[int] = None
    adjust_per_customization: Optional[int] = None


class RecipeResponse(BaseModel):
    id: str
    food_id: str
    ingredient_id: str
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