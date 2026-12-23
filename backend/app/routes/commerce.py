from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AppUser
from app.schemas.commerce import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
    OrderCreateRequest,
    OrderPreviewRequest,
    OrderPreviewResponse,
    OrderResponse,
)
from app.schemas.dataset import DishResponse, RestaurantResponse
from app.services.commerce import (
    CommerceError,
    add_cart_item,
    advance_order,
    cancel_order,
    delete_cart_item,
    get_cart,
    get_menu,
    get_order,
    get_restaurant,
    list_orders,
    place_order,
    preview_order,
    search_restaurants,
    update_cart_item,
)


router = APIRouter(prefix="/api", tags=["commerce"])


def handle_commerce_error(exc: CommerceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.get("/restaurants", response_model=list[RestaurantResponse])
def restaurants(
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = Query(
        default=None
    ),
    allergens: list[str] | None = Query(default=None),
    max_price: Decimal | None = Query(default=None, gt=0),
    min_rating: Decimal | None = Query(default=None, ge=0, le=5),
    open_only: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    try:
        return search_restaurants(
            db,
            city=city,
            cuisine=cuisine,
            diet=diet,
            allergens=allergens or [],
            max_price=max_price,
            min_rating=min_rating,
            open_only=open_only,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Restaurant database unavailable",
        ) from exc


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantResponse)
def restaurant_detail(
    restaurant_id: str,
    db: Session = Depends(get_db),
):
    try:
        return get_restaurant(db, restaurant_id)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Restaurant database unavailable",
        ) from exc


@router.get(
    "/restaurants/{restaurant_id}/menu",
    response_model=list[DishResponse],
)
def restaurant_menu(
    restaurant_id: str,
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = Query(
        default=None
    ),
    allergens: list[str] | None = Query(default=None),
    max_price: Decimal | None = Query(default=None, gt=0),
    min_rating: Decimal | None = Query(default=None, ge=0, le=5),
    spice_level: Literal["mild", "medium", "hot", "very_hot"] | None = Query(
        default=None
    ),
    db: Session = Depends(get_db),
):
    try:
        return get_menu(
            db,
            restaurant_id,
            diet=diet,
            allergens=allergens or [],
            max_price=max_price,
            min_rating=min_rating,
            spice_level=spice_level,
        )
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Menu database unavailable",
        ) from exc


@router.get("/cart", response_model=CartResponse)
def cart(
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_cart(db, user)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart database unavailable",
        ) from exc


@router.post("/cart/items", response_model=CartResponse)
def cart_add_item(
    payload: CartItemCreate,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_cart_item(db, user, payload)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart database unavailable",
        ) from exc


@router.patch("/cart/items/{dish_id}", response_model=CartResponse)
def cart_update_item(
    dish_id: str,
    payload: CartItemUpdate,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_cart_item(db, user, dish_id, payload)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart database unavailable",
        ) from exc


@router.delete(
    "/cart/items/{dish_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def cart_delete_item(
    dish_id: str,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        delete_cart_item(db, user, dish_id)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cart database unavailable",
        ) from exc


@router.post("/orders/preview", response_model=OrderPreviewResponse)
def order_preview(
    payload: OrderPreviewRequest,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return preview_order(db, user, payload)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc


@router.post(
    "/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def order_create(
    payload: OrderCreateRequest,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return place_order(db, user, payload)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc


@router.get("/orders", response_model=list[OrderResponse])
def orders(
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return list_orders(db, user.id)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc


@router.get("/orders/{order_id}", response_model=OrderResponse)
def order_detail(
    order_id: UUID,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_order(db, user.id, order_id)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc


@router.post("/orders/{order_id}/cancel", response_model=OrderResponse)
def order_cancel(
    order_id: UUID,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return cancel_order(db, user.id, order_id)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc


@router.post("/orders/{order_id}/advance", response_model=OrderResponse)
def order_advance(
    order_id: UUID,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return advance_order(db, user.id, order_id)
    except CommerceError as exc:
        raise handle_commerce_error(exc) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Order database unavailable",
        ) from exc
