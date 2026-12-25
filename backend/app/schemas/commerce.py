from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
OrderStatus = Literal[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
    "CANCELLED",
]


class CartItemCreate(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1)
    special_instructions: str | None = Field(default=None, max_length=500)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)
    special_instructions: str | None = Field(default=None, max_length=500)


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    special_instructions: str | None = None
    is_veg: bool
    is_jain_friendly: bool
    allergens: list[str]
    spice_level: str | None = None
    prep_time_minutes: int


class CartResponse(BaseModel):
    cart_id: UUID
    status: str
    restaurant_id: str | None = None
    items: list[CartItemResponse]
    subtotal: Decimal


class OrderPreviewRequest(BaseModel):
    address_id: UUID | None = None


class OrderPreviewResponse(BaseModel):
    cart_id: UUID
    restaurant_id: str
    address_id: UUID
    address_line: str
    city: str
    items: list[CartItemResponse]
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    estimated_delivery_minutes: int
    distance_km: float | None = None
    travel_minutes: int
    eta_source: Literal["coordinates", "fallback"]
    requires_second_confirmation: bool


class OrderCreateRequest(BaseModel):
    address_id: UUID | None = None
    high_value_confirmed: bool = False


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dish_id: str
    dish_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class OrderStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    old_status: str | None = None
    new_status: OrderStatus
    changed_at: datetime
    note: str | None = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    restaurant_id: str
    address_id: UUID
    status: OrderStatus
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    estimated_delivery_minutes: int | None = None
    placed_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]
    status_history: list[OrderStatusHistoryResponse]
