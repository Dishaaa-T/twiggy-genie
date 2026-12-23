from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RestaurantDataset(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float | None = None
    lng: float | None = None
    rating: Decimal | None = None
    open_hours: str
    is_open: bool
    price_band: int


class DishDataset(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    allergens: list[str]
    price: Decimal = Field(gt=0)
    prep_minutes: int = Field(gt=0)
    rating: Decimal | None = None


class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: list[str]
    description: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    rating: Decimal | None = None
    open_hours: object
    is_open: bool
    price_band: str | None = None


class DishResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    name: str
    description: str | None = None
    price: Decimal
    is_veg: bool
    is_jain_friendly: bool
    spice_level: str | None = None
    allergens: list[str]
    category: str | None = None
    prep_time_minutes: int
    rating: Decimal | None = None
    is_available: bool
