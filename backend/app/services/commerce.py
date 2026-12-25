from datetime import datetime, timedelta, timezone
from decimal import Decimal
from math import asin, cos, radians, sin, sqrt
from uuid import UUID

from sqlalchemy import and_, exists, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AppUser,
    Cart,
    CartItem,
    Dish,
    OrderConfirmation,
    Order,
    OrderItem,
    OrderStatusHistory,
    Restaurant,
    UserAddress,
)
from app.schemas.commerce import (
    CartItemCreate,
    CartItemUpdate,
    CartItemResponse,
    CartResponse,
    OrderCreateRequest,
    OrderPreviewRequest,
)


ORDER_STATUS_SEQUENCE = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}
CANCELLABLE_STATUSES = {"PLACED", "ACCEPTED", "PREPARING"}
HIGH_VALUE_THRESHOLD = Decimal("2000")


class CommerceError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def normalize_allergens(allergens: list[str]) -> set[str]:
    return {allergen.strip().lower() for allergen in allergens if allergen.strip()}


def dish_allowed_for_profile(user: AppUser, dish: Dish) -> bool:
    if user.diet == "veg" and not dish.is_veg:
        return False
    if user.diet == "jain" and not dish.is_jain_friendly:
        return False
    if user.diet == "eggetarian" and dish.category not in {"veg", "egg"}:
        return False

    user_allergens = normalize_allergens(user.allergens)
    dish_allergens = normalize_allergens(dish.allergens)
    return user_allergens.isdisjoint(dish_allergens)


def validate_high_value_confirmation(
    total: Decimal,
    high_value_confirmed: bool,
) -> None:
    if total > HIGH_VALUE_THRESHOLD and not high_value_confirmed:
        raise CommerceError(
            409,
            "Explicit confirmation is required for orders above INR 2,000",
        )


def validate_confirmation_state(
    *,
    confirmation: OrderConfirmation,
    user_id: UUID,
    now: datetime | None = None,
) -> None:
    if confirmation.user_id != user_id:
        raise CommerceError(403, "Confirmation belongs to another user")
    if confirmation.consumed_at is not None:
        raise CommerceError(409, "Confirmation has already been consumed")
    if confirmation.expires_at <= (now or datetime.now(timezone.utc)):
        raise CommerceError(409, "Confirmation has expired")


def validate_confirmation_snapshot(
    *,
    confirmation_snapshot: dict,
    current_snapshot: dict,
) -> None:
    if current_snapshot != confirmation_snapshot:
        raise CommerceError(409, "Cart has changed since preview")


def haversine_km(
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> float:
    latitude_delta = radians(latitude_2 - latitude_1)
    longitude_delta = radians(longitude_2 - longitude_1)
    haversine = (
        sin(latitude_delta / 2) ** 2
        + cos(radians(latitude_1))
        * cos(radians(latitude_2))
        * sin(longitude_delta / 2) ** 2
    )
    return 2 * 6371 * asin(sqrt(haversine))


def calculate_eta(
    *,
    prep_minutes: int,
    restaurant: Restaurant,
    address: UserAddress,
) -> tuple[int, float | None, int, str]:
    """Use 30-minute travel fallback when either endpoint lacks coordinates."""
    if (
        restaurant.latitude is None
        or restaurant.longitude is None
        or address.latitude is None
        or address.longitude is None
    ):
        return prep_minutes + 30, None, 30, "fallback"

    distance_km = haversine_km(
        restaurant.latitude,
        restaurant.longitude,
        address.latitude,
        address.longitude,
    )
    travel_minutes = max(5, int(distance_km / 30 * 60 + 0.999))
    return prep_minutes + travel_minutes, distance_km, travel_minutes, "coordinates"


def apply_diet_filter(statement, diet: str):
    if diet == "veg":
        return statement.where(Dish.is_veg.is_(True))
    if diet == "jain":
        return statement.where(Dish.is_jain_friendly.is_(True))
    if diet == "eggetarian":
        return statement.where(Dish.category.in_(["veg", "egg"]))
    return statement


def search_restaurants(
    db: Session,
    *,
    city: str | None,
    cuisine: str | None,
    diet: str | None,
    allergens: list[str],
    max_price: Decimal | None,
    min_rating: Decimal | None,
    open_only: bool,
) -> list[Restaurant]:
    statement = select(Restaurant)

    if city:
        statement = statement.where(func.lower(Restaurant.city) == city.lower())
    if cuisine:
        statement = statement.where(Restaurant.cuisine.contains([cuisine]))
    if min_rating is not None:
        statement = statement.where(Restaurant.rating >= min_rating)
    if open_only:
        statement = statement.where(Restaurant.is_open.is_(True))

    menu_conditions = [Dish.restaurant_id == Restaurant.id, Dish.is_available.is_(True)]
    if diet:
        if diet == "veg":
            menu_conditions.append(Dish.is_veg.is_(True))
        elif diet == "jain":
            menu_conditions.append(Dish.is_jain_friendly.is_(True))
        elif diet == "eggetarian":
            menu_conditions.append(Dish.category.in_(["veg", "egg"]))
    if allergens:
        normalized = sorted(normalize_allergens(allergens))
        menu_conditions.append(~Dish.allergens.overlap(normalized))
    if max_price is not None:
        menu_conditions.append(Dish.price <= max_price)

    if len(menu_conditions) > 2:
        statement = statement.where(
            exists(select(1).select_from(Dish).where(and_(*menu_conditions)))
        )

    return list(
        db.scalars(statement.order_by(Restaurant.rating.desc().nulls_last()))
    )


def get_restaurant(db: Session, restaurant_id: str) -> Restaurant:
    restaurant = db.scalar(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    )
    if restaurant is None:
        raise CommerceError(404, "Restaurant not found")
    return restaurant


def get_menu(
    db: Session,
    restaurant_id: str,
    *,
    diet: str | None,
    allergens: list[str],
    max_price: Decimal | None,
    min_rating: Decimal | None,
    spice_level: str | None,
) -> list[Dish]:
    get_restaurant(db, restaurant_id)
    statement = select(Dish).where(
        Dish.restaurant_id == restaurant_id,
        Dish.is_available.is_(True),
    )

    if diet:
        statement = apply_diet_filter(statement, diet)
    if allergens:
        normalized = sorted(normalize_allergens(allergens))
        statement = statement.where(~Dish.allergens.overlap(normalized))
    if max_price is not None:
        statement = statement.where(Dish.price <= max_price)
    if min_rating is not None:
        statement = statement.where(Dish.rating >= min_rating)
    if spice_level:
        statement = statement.where(Dish.spice_level == spice_level)

    return list(
        db.scalars(
            statement.order_by(Dish.rating.desc().nulls_last(), Dish.price.asc())
        )
    )


def get_or_create_active_cart(db: Session, user_id: UUID) -> Cart:
    cart = db.scalar(
        select(Cart)
        .where(Cart.user_id == user_id, Cart.status == "active")
        .order_by(Cart.created_at.desc())
        .limit(1)
    )
    if cart is not None:
        return cart

    cart = Cart(user_id=user_id, status="active")
    db.add(cart)
    try:
        db.commit()
        db.refresh(cart)
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Cart database unavailable") from exc
    return cart


def load_cart_items(db: Session, cart_id: UUID) -> list[CartItem]:
    return list(
        db.scalars(
            select(CartItem)
            .options(selectinload(CartItem.dish))
            .where(CartItem.cart_id == cart_id)
            .order_by(CartItem.added_at)
        )
    )


def cart_item_to_response(item: CartItem) -> CartItemResponse:
    dish = item.dish
    return CartItemResponse(
        id=item.id,
        dish_id=item.dish_id,
        dish_name=dish.name,
        quantity=item.quantity,
        unit_price=dish.price,
        line_total=dish.price * item.quantity,
        special_instructions=item.special_instructions,
        is_veg=dish.is_veg,
        is_jain_friendly=dish.is_jain_friendly,
        allergens=dish.allergens,
        spice_level=dish.spice_level,
        prep_time_minutes=dish.prep_time_minutes,
    )


def build_cart_response(db: Session, cart: Cart) -> CartResponse:
    items = load_cart_items(db, cart.id)
    restaurant_ids = {item.dish.restaurant_id for item in items}
    if len(restaurant_ids) > 1:
        raise CommerceError(409, "Cart contains dishes from multiple restaurants")

    responses = [cart_item_to_response(item) for item in items]
    return CartResponse(
        cart_id=cart.id,
        status=cart.status,
        restaurant_id=next(iter(restaurant_ids), None),
        items=responses,
        subtotal=sum(
            (item.line_total for item in responses),
            start=Decimal("0"),
        ),
    )


def get_cart(db: Session, user: AppUser) -> CartResponse:
    cart = get_or_create_active_cart(db, user.id)
    return build_cart_response(db, cart)


def validate_dish_for_user(user: AppUser, dish: Dish) -> None:
    if not dish.is_available:
        raise CommerceError(409, "Dish is unavailable")
    if not dish_allowed_for_profile(user, dish):
        raise CommerceError(
            409,
            "Dish conflicts with the user's diet or allergen preferences",
        )


def add_cart_item(
    db: Session,
    user: AppUser,
    payload: CartItemCreate,
) -> CartResponse:
    cart = get_or_create_active_cart(db, user.id)
    dish = db.scalar(select(Dish).where(Dish.id == payload.dish_id))
    if dish is None:
        raise CommerceError(404, "Dish not found")
    validate_dish_for_user(user, dish)

    items = load_cart_items(db, cart.id)
    restaurant_ids = {item.dish.restaurant_id for item in items}
    if restaurant_ids and dish.restaurant_id not in restaurant_ids:
        raise CommerceError(409, "Cart may contain dishes from only one restaurant")

    existing = next(
        (item for item in items if item.dish_id == payload.dish_id),
        None,
    )
    try:
        if existing is None:
            db.add(
                CartItem(
                    cart_id=cart.id,
                    dish_id=dish.id,
                    quantity=payload.quantity,
                    special_instructions=payload.special_instructions,
                )
            )
        else:
            existing.quantity += payload.quantity
            if payload.special_instructions is not None:
                existing.special_instructions = payload.special_instructions
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Cart database unavailable") from exc

    return get_cart(db, user)


def update_cart_item(
    db: Session,
    user: AppUser,
    dish_id: str,
    payload: CartItemUpdate,
) -> CartResponse:
    cart = get_or_create_active_cart(db, user.id)
    item = db.scalar(
        select(CartItem)
        .options(selectinload(CartItem.dish))
        .where(CartItem.cart_id == cart.id, CartItem.dish_id == dish_id)
    )
    if item is None:
        raise CommerceError(404, "Cart item not found")

    validate_dish_for_user(user, item.dish)
    item.quantity = payload.quantity
    if "special_instructions" in payload.model_fields_set:
        item.special_instructions = payload.special_instructions

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Cart database unavailable") from exc

    return get_cart(db, user)


def delete_cart_item(db: Session, user: AppUser, dish_id: str) -> None:
    cart = get_or_create_active_cart(db, user.id)
    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
    )
    if item is None:
        raise CommerceError(404, "Cart item not found")

    try:
        db.delete(item)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Cart database unavailable") from exc


def validate_cart(
    db: Session,
    user: AppUser,
    cart: Cart,
) -> tuple[list[CartItem], Restaurant]:
    items = load_cart_items(db, cart.id)
    if not items:
        raise CommerceError(400, "Cart is empty")

    restaurant_ids = {item.dish.restaurant_id for item in items}
    if len(restaurant_ids) != 1:
        raise CommerceError(409, "Cart must contain dishes from one restaurant")

    restaurant_id = next(iter(restaurant_ids))
    restaurant = db.scalar(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    )
    if restaurant is None:
        raise CommerceError(404, "Restaurant not found")
    if not restaurant.is_open:
        raise CommerceError(409, "Restaurant is closed")

    for item in items:
        validate_dish_for_user(user, item.dish)

    return items, restaurant


def get_address(
    db: Session,
    user_id: UUID,
    address_id: UUID | None,
) -> UserAddress:
    if address_id is not None:
        address = db.scalar(
            select(UserAddress).where(
                UserAddress.id == address_id,
                UserAddress.user_id == user_id,
            )
        )
    else:
        address = db.scalar(
            select(UserAddress)
            .where(
                UserAddress.user_id == user_id,
                UserAddress.is_default.is_(True),
            )
            .order_by(UserAddress.created_at)
            .limit(1)
        )

    if address is None:
        raise CommerceError(404, "Delivery address not found")
    return address


def build_preview(
    db: Session,
    user: AppUser,
    payload: OrderPreviewRequest,
) -> dict:
    cart = get_or_create_active_cart(db, user.id)
    items, restaurant = validate_cart(db, user, cart)
    address = get_address(db, user.id, payload.address_id)

    prep_minutes = max(item.dish.prep_time_minutes for item in items)
    estimated_minutes, distance_km, travel_minutes, eta_source = calculate_eta(
        prep_minutes=prep_minutes,
        restaurant=restaurant,
        address=address,
    )
    subtotal = sum(
        (item.dish.price * item.quantity for item in items),
        start=Decimal("0"),
    )
    delivery_fee = Decimal("0")
    total = subtotal + delivery_fee

    return {
        "cart_id": cart.id,
        "restaurant_id": restaurant.id,
        "address_id": address.id,
        "address_line": address.address_line,
        "city": address.city,
        "items": [cart_item_to_response(item) for item in items],
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "estimated_delivery_minutes": estimated_minutes,
        "distance_km": distance_km,
        "travel_minutes": travel_minutes,
        "eta_source": eta_source,
        "requires_second_confirmation": total > HIGH_VALUE_THRESHOLD,
    }


def preview_order(
    db: Session,
    user: AppUser,
    payload: OrderPreviewRequest,
) -> dict:
    return build_preview(db, user, payload)


def place_order(
    db: Session,
    user: AppUser,
    payload: OrderCreateRequest,
) -> Order:
    preview = build_preview(
        db,
        user,
        OrderPreviewRequest(address_id=payload.address_id),
    )
    validate_high_value_confirmation(
        preview["total"],
        payload.high_value_confirmed,
    )
    cart = db.scalar(select(Cart).where(Cart.id == preview["cart_id"]))
    if cart is None:
        raise CommerceError(404, "Cart not found")

    order = Order(
        user_id=user.id,
        restaurant_id=preview["restaurant_id"],
        address_id=preview["address_id"],
        status="PLACED",
        subtotal=preview["subtotal"],
        delivery_fee=preview["delivery_fee"],
        total=preview["total"],
        estimated_delivery_minutes=preview["estimated_delivery_minutes"],
    )
    db.add(order)

    try:
        db.flush()
        db.add_all(
            [
                OrderItem(
                    order_id=order.id,
                    dish_id=item.dish_id,
                    dish_name=item.dish_name,
                    unit_price=item.unit_price,
                    quantity=item.quantity,
                    line_total=item.line_total,
                )
                for item in preview["items"]
            ]
        )
        db.add(
            OrderStatusHistory(
                order_id=order.id,
                old_status=None,
                new_status="PLACED",
                note="Order placed",
            )
        )
        cart.status = "checked_out"
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Order database unavailable") from exc

    return get_order(db, user.id, order.id)


def snapshot_from_preview(preview: dict) -> dict:
    return {
        "cart_id": str(preview["cart_id"]),
        "restaurant_id": preview["restaurant_id"],
        "address_id": str(preview["address_id"]),
        "items": [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "special_instructions": item.special_instructions,
            }
            for item in preview["items"]
        ],
        "subtotal": str(preview["subtotal"]),
        "delivery_fee": str(preview["delivery_fee"]),
        "total": str(preview["total"]),
        "estimated_delivery_minutes": preview[
            "estimated_delivery_minutes"
        ],
        "requires_second_confirmation": preview[
            "requires_second_confirmation"
        ],
    }


def create_order_confirmation(
    db: Session,
    user: AppUser,
    payload: OrderPreviewRequest,
) -> OrderConfirmation:
    preview = build_preview(db, user, payload)
    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=preview["cart_id"],
        cart_snapshot=snapshot_from_preview(preview),
        total=preview["total"],
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.add(confirmation)
    try:
        db.commit()
        db.refresh(confirmation)
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Confirmation database unavailable") from exc
    return confirmation


def place_confirmed_order(
    db: Session,
    user: AppUser,
    confirmation_id: UUID,
    high_value_confirmed: bool = False,
) -> Order:
    confirmation = db.scalar(
        select(OrderConfirmation)
        .where(OrderConfirmation.id == confirmation_id)
        .with_for_update()
    )
    if confirmation is None:
        raise CommerceError(404, "Confirmation not found")
    validate_confirmation_state(
        confirmation=confirmation,
        user_id=user.id,
    )

    preview = build_preview(
        db,
        user,
        OrderPreviewRequest(address_id=confirmation.cart_snapshot["address_id"]),
    )
    current_snapshot = snapshot_from_preview(preview)
    validate_confirmation_snapshot(
        confirmation_snapshot=confirmation.cart_snapshot,
        current_snapshot=current_snapshot,
    )
    if preview["total"] != confirmation.total:
        raise CommerceError(409, "Order total has changed since preview")
    validate_high_value_confirmation(
        confirmation.total,
        high_value_confirmed
        or not confirmation.cart_snapshot.get(
            "requires_second_confirmation",
            False,
        ),
    )

    cart = db.scalar(
        select(Cart).where(
            Cart.id == confirmation.cart_id,
            Cart.user_id == user.id,
        )
    )
    if cart is None:
        raise CommerceError(404, "Cart not found")

    order = Order(
        user_id=user.id,
        restaurant_id=preview["restaurant_id"],
        address_id=preview["address_id"],
        status="PLACED",
        subtotal=preview["subtotal"],
        delivery_fee=preview["delivery_fee"],
        total=preview["total"],
        estimated_delivery_minutes=preview["estimated_delivery_minutes"],
    )
    db.add(order)

    try:
        db.flush()
        db.add_all(
            [
                OrderItem(
                    order_id=order.id,
                    dish_id=item.dish_id,
                    dish_name=item.dish_name,
                    unit_price=item.unit_price,
                    quantity=item.quantity,
                    line_total=item.line_total,
                )
                for item in preview["items"]
            ]
        )
        db.add(
            OrderStatusHistory(
                order_id=order.id,
                old_status=None,
                new_status="PLACED",
                note="Order placed from confirmation",
            )
        )
        confirmation.consumed_at = datetime.now(timezone.utc)
        cart.status = "checked_out"
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Confirmed order database unavailable") from exc

    return get_order(db, user.id, order.id)


def get_order(db: Session, user_id: UUID, order_id: UUID) -> Order:
    order = db.scalar(
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_history),
        )
        .where(Order.id == order_id, Order.user_id == user_id)
    )
    if order is None:
        raise CommerceError(404, "Order not found")
    return order


def list_orders(db: Session, user_id: UUID) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .options(
                selectinload(Order.items),
                selectinload(Order.status_history),
            )
            .where(Order.user_id == user_id)
            .order_by(Order.placed_at.desc())
        )
    )


def add_status_history(
    db: Session,
    order: Order,
    *,
    new_status: str,
    note: str,
) -> None:
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=order.status,
            new_status=new_status,
            note=note,
        )
    )
    order.status = new_status
    order.updated_at = datetime.now(timezone.utc)


def cancel_order(db: Session, user_id: UUID, order_id: UUID) -> Order:
    order = get_order(db, user_id, order_id)
    if order.status not in CANCELLABLE_STATUSES:
        raise CommerceError(
            409,
            "Order cannot be cancelled in its current status",
        )

    add_status_history(
        db,
        order,
        new_status="CANCELLED",
        note="Cancelled by user",
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Order database unavailable") from exc

    return get_order(db, user_id, order_id)


def advance_order(db: Session, user_id: UUID, order_id: UUID) -> Order:
    order = get_order(db, user_id, order_id)
    next_status = ORDER_STATUS_SEQUENCE.get(order.status)
    if next_status is None:
        raise CommerceError(409, "Order lifecycle is already complete")

    add_status_history(
        db,
        order,
        new_status=next_status,
        note="Order lifecycle advanced",
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise CommerceError(503, "Order database unavailable") from exc

    return get_order(db, user_id, order_id)
