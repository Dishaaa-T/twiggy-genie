from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SearchRestaurantsInput(BaseModel):
    city: str | None = None
    cuisine: str | None = None
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None
    allergens: list[str] = Field(default_factory=list)
    max_price: Decimal | None = Field(default=None, gt=0)
    min_rating: Decimal | None = Field(default=None, ge=0, le=5)
    open_only: bool = True


class GetMenuInput(BaseModel):
    restaurant_id: str = Field(min_length=1)
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None
    allergens: list[str] = Field(default_factory=list)
    max_price: Decimal | None = Field(default=None, gt=0)
    min_rating: Decimal | None = Field(default=None, ge=0, le=5)
    spice_level: Literal["mild", "medium", "hot", "very_hot"] | None = None


class AddToCartInput(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1)
    special_instructions: str | None = Field(default=None, max_length=500)


class PreviewOrderInput(BaseModel):
    address_id: UUID | None = None


class ConfirmationResponse(BaseModel):
    confirmation_id: UUID
    expires_at: datetime
    cart_id: UUID
    restaurant_id: str
    address_id: UUID
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    estimated_delivery_minutes: int
    requires_second_confirmation: bool


class PlaceOrderInput(BaseModel):
    confirmation_id: UUID
    high_value_confirmed: bool = Field(
        default=False,
        description=(
            "Set true only after the user explicitly confirms an order "
            "whose total exceeds INR 2,000."
        ),
    )


class OrderIdInput(BaseModel):
    order_id: UUID
