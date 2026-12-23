from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    phone: str | None = None
    diet: Diet
    allergens: list[str]
    default_budget: Decimal
    city: str
    created_at: datetime
    updated_at: datetime


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    diet: Diet | None = None
    allergens: list[str] | None = None
    default_budget: float | None = Field(default=None, gt=0)
    city: str | None = Field(default=None, min_length=1, max_length=100)


class AddressCreateRequest(BaseModel):
    label: str = Field(default="Home", min_length=1, max_length=100)
    address_line: str = Field(min_length=1, max_length=500)
    city: str = Field(min_length=1, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    is_default: bool = False


class AddressUpdateRequest(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=100)
    address_line: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
    )
    city: str | None = Field(default=None, min_length=1, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    is_default: bool | None = None


class AddressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    label: str
    address_line: str
    city: str
    latitude: float | None = None
    longitude: float | None = None
    is_default: bool
    created_at: datetime
