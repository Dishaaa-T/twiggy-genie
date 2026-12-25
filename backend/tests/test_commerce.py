from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from app.main import app
from app.models import AppUser, Dish, Restaurant, UserAddress
from app.services.commerce import (
    ORDER_STATUS_SEQUENCE,
    calculate_eta,
    dish_allowed_for_profile,
    validate_confirmation_state,
    validate_confirmation_snapshot,
    validate_high_value_confirmation,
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


def test_high_value_order_requires_second_confirmation():
    try:
        validate_high_value_confirmation(Decimal("2001"), False)
    except Exception as exc:
        assert exc.status_code == 409
        assert "above INR 2,000" in exc.detail
    else:
        raise AssertionError("High-value order was accepted without confirmation")


def test_high_value_order_accepts_explicit_confirmation():
    validate_high_value_confirmation(Decimal("2001"), True)


def test_order_at_threshold_does_not_require_second_confirmation():
    validate_high_value_confirmation(Decimal("2000"), False)


def test_confirmation_state_rejects_other_user():
    confirmation = SimpleNamespace(
        user_id=uuid4(),
        consumed_at=None,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )

    try:
        validate_confirmation_state(
            confirmation=confirmation,
            user_id=uuid4(),
        )
    except Exception as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("Other user's confirmation was accepted")


def test_confirmation_state_rejects_expired_or_reused_confirmation():
    expired = SimpleNamespace(
        user_id=uuid4(),
        consumed_at=None,
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
    )
    reused = SimpleNamespace(
        user_id=expired.user_id,
        consumed_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )

    for confirmation in (expired, reused):
        try:
            validate_confirmation_state(
                confirmation=confirmation,
                user_id=confirmation.user_id,
            )
        except Exception as exc:
            assert exc.status_code == 409
        else:
            raise AssertionError("Expired or reused confirmation was accepted")


def test_confirmation_snapshot_rejects_cart_change():
    try:
        validate_confirmation_snapshot(
            confirmation_snapshot={"items": [{"dish_id": "D0001"}]},
            current_snapshot={"items": [{"dish_id": "D0002"}]},
        )
    except Exception as exc:
        assert exc.status_code == 409
    else:
        raise AssertionError("Changed cart was accepted")
