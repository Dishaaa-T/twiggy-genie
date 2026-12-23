from decimal import Decimal

from app.main import app
from app.models import AppUser, Dish, Restaurant, UserAddress
from app.services.commerce import (
    ORDER_STATUS_SEQUENCE,
    calculate_eta,
    dish_allowed_for_profile,
)


def make_user(diet: str, allergens: list[str]) -> AppUser:
    return AppUser(
        email="test@example.com",
        password_hash="hash",
        full_name="Test",
        diet=diet,
        allergens=allergens,
        default_budget=Decimal("500"),
        city="Pune",
    )


def make_dish(
    *,
    is_veg: bool,
    category: str,
    is_jain_friendly: bool,
    allergens: list[str],
) -> Dish:
    return Dish(
        id="DTEST",
        restaurant_id="RTEST",
        name="Test Dish",
        price=Decimal("250"),
        is_veg=is_veg,
        is_jain_friendly=is_jain_friendly,
        category=category,
        allergens=allergens,
        prep_time_minutes=15,
        is_available=True,
    )


def test_veg_profile_rejects_nonveg_dish():
    user = make_user("veg", [])
    dish = make_dish(
        is_veg=False,
        category="nonveg",
        is_jain_friendly=False,
        allergens=[],
    )

    assert not dish_allowed_for_profile(user, dish)


def test_jain_profile_requires_jain_friendly_dish():
    user = make_user("jain", [])
    dish = make_dish(
        is_veg=True,
        category="veg",
        is_jain_friendly=False,
        allergens=[],
    )

    assert not dish_allowed_for_profile(user, dish)


def test_eggetarian_profile_accepts_egg_dish():
    user = make_user("eggetarian", [])
    dish = make_dish(
        is_veg=False,
        category="egg",
        is_jain_friendly=False,
        allergens=["egg"],
    )

    assert dish_allowed_for_profile(user, dish)


def test_profile_allergen_check_is_case_insensitive():
    user = make_user("nonveg", ["Peanuts"])
    dish = make_dish(
        is_veg=False,
        category="nonveg",
        is_jain_friendly=False,
        allergens=["peanuts"],
    )

    assert not dish_allowed_for_profile(user, dish)


def test_eta_uses_coordinates():
    restaurant = Restaurant(
        id="RTEST",
        name="Test",
        city="Pune",
        cuisine=["Test"],
        latitude=18.5204,
        longitude=73.8567,
        is_open=True,
    )
    address = UserAddress(
        user_id="00000000-0000-0000-0000-000000000001",
        address_line="Test",
        city="Pune",
        latitude=18.5204,
        longitude=73.8567,
    )

    eta, distance, travel, source = calculate_eta(
        prep_minutes=15,
        restaurant=restaurant,
        address=address,
    )

    assert eta == 20
    assert distance == 0
    assert travel == 5
    assert source == "coordinates"


def test_eta_falls_back_when_coordinates_missing():
    restaurant = Restaurant(
        id="RTEST",
        name="Test",
        city="Pune",
        cuisine=["Test"],
        latitude=None,
        longitude=None,
        is_open=True,
    )
    address = UserAddress(
        user_id="00000000-0000-0000-0000-000000000001",
        address_line="Test",
        city="Pune",
        latitude=None,
        longitude=None,
    )

    eta, distance, travel, source = calculate_eta(
        prep_minutes=15,
        restaurant=restaurant,
        address=address,
    )

    assert eta == 45
    assert distance is None
    assert travel == 30
    assert source == "fallback"


def test_order_lifecycle_sequence():
    assert ORDER_STATUS_SEQUENCE == {
        "PLACED": "ACCEPTED",
        "ACCEPTED": "PREPARING",
        "PREPARING": "OUT_FOR_DELIVERY",
        "OUT_FOR_DELIVERY": "DELIVERED",
    }


def test_commerce_routes_are_registered():
    paths = app.openapi()["paths"]

    assert "/api/restaurants" in paths
    assert "/api/restaurants/{restaurant_id}/menu" in paths
    assert "/api/cart/items" in paths
    assert "/api/orders/preview" in paths
    assert "/api/orders" in paths
    assert "/api/orders/{order_id}/cancel" in paths
    assert "/api/orders/{order_id}/advance" in paths
