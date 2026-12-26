"""Menu-related schemas."""

from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID


class CustomizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price_delta: int
    is_required: bool = False


class CustomizationResponse(BaseModel):
    id: UUID
    name: str
    price_delta: int
    is_required: bool

    model_config = {"from_attributes": True}


class FoodCreate(BaseModel):
    category_id: UUID
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    price: int = Field(gt=0)
    cook_seconds: float = Field(ge=0)
    is_available: bool = True
    customizations: list[CustomizationCreate] = []


class FoodResponse(BaseModel):
    id: UUID
    category_id: UUID
    name: str
    description: Optional[str]
    price: int
    cook_seconds: float
    is_available: bool
    is_soft_deleted: bool
    customizations: list[CustomizationResponse] = []

    model_config = {"from_attributes": True}


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    is_active: bool = True


class CategoryResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    is_active: bool
    foods: list[FoodResponse] = []

    model_config = {"from_attributes": True}


class FoodUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    price: Optional[int] = Field(None, gt=0)
    cook_seconds: Optional[float] = Field(default=None, ge=0)
    is_available: Optional[bool] = None
