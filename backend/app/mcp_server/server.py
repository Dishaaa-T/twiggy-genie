from decimal import Decimal
from typing import Literal, NoReturn
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.mcp_server.auth import current_mcp_user_id
from app.models import AppUser
from app.schemas.commerce import (
    CartItemCreate,
    CartResponse,
    OrderPreviewRequest,
    OrderResponse,
)
from app.schemas.dataset import DishResponse, RestaurantResponse
from app.schemas.mcp import ConfirmationResponse
from app.services.auth import get_user_by_id
from app.services.commerce import (
    CommerceError,
    add_cart_item,
    cancel_order,
    create_order_confirmation,
    get_cart,
    get_menu,
    get_order,
    place_confirmed_order,
    search_restaurants,
)


mcp_server = MCPServer(
    name="twiggy-genie",
    title="Twiggy Genie",
    description="Authenticated MCP tools for food discovery and ordering",
)


def _get_user() -> tuple[AppUser, object]:
    user_id = current_mcp_user_id.get()
    if user_id is None:
        raise CommerceError(401, "Bearer token required")

    db = SessionLocal()
    user = get_user_by_id(db, user_id)
    if user is None:
        db.close()
        raise CommerceError(401, "User not found")
    return user, db


def _raise_tool_error(exc: CommerceError | SQLAlchemyError) -> NoReturn:
    if isinstance(exc, CommerceError):
        raise ToolError(exc.detail) from exc
    raise ToolError("Database unavailable") from exc


@mcp_server.tool(name="search_restaurants")
def search_restaurants_tool(
    city: str | None = None,
    cuisine: str | None = None,
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None,
    allergens: list[str] | None = None,
    max_price: Decimal | None = None,
    min_rating: Decimal | None = None,
    open_only: bool = True,
) -> list[RestaurantResponse]:
    db = SessionLocal()
    try:
        return [
            RestaurantResponse.model_validate(restaurant)
            for restaurant in search_restaurants(
                db,
                city=city,
                cuisine=cuisine,
                diet=diet,
                allergens=allergens or [],
                max_price=max_price,
                min_rating=min_rating,
                open_only=open_only,
            )
        ]
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        db.close()


@mcp_server.tool(name="get_menu")
def get_menu_tool(
    restaurant_id: str,
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None,
    allergens: list[str] | None = None,
    max_price: Decimal | None = None,
    min_rating: Decimal | None = None,
    spice_level: Literal["mild", "medium", "hot", "very_hot"] | None = None,
) -> list[DishResponse]:
    db = SessionLocal()
    try:
        return [
            DishResponse.model_validate(dish)
            for dish in get_menu(
                db,
                restaurant_id,
                diet=diet,
                allergens=allergens or [],
                max_price=max_price,
                min_rating=min_rating,
                spice_level=spice_level,
            )
        ]
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        db.close()


@mcp_server.tool(name="add_to_cart")
def add_to_cart_tool(
    dish_id: str,
    quantity: int = 1,
    special_instructions: str | None = None,
) -> CartResponse:
    try:
        user, db = _get_user()
        return add_cart_item(
            db,
            user,
            CartItemCreate(
                dish_id=dish_id,
                quantity=quantity,
                special_instructions=special_instructions,
            ),
        )
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


@mcp_server.tool(name="view_cart")
def view_cart_tool() -> CartResponse:
    try:
        user, db = _get_user()
        return get_cart(db, user)
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


@mcp_server.tool(name="preview_order")
def preview_order_tool(
    address_id: UUID | None = None,
) -> ConfirmationResponse:
    try:
        user, db = _get_user()
        confirmation = create_order_confirmation(
            db,
            user,
            OrderPreviewRequest(address_id=address_id),
        )
        return ConfirmationResponse(
            confirmation_id=confirmation.id,
            expires_at=confirmation.expires_at,
            cart_id=confirmation.cart_id,
            restaurant_id=confirmation.cart_snapshot["restaurant_id"],
            address_id=UUID(confirmation.cart_snapshot["address_id"]),
            subtotal=confirmation.cart_snapshot["subtotal"],
            delivery_fee=confirmation.cart_snapshot["delivery_fee"],
            total=confirmation.total,
            estimated_delivery_minutes=confirmation.cart_snapshot[
                "estimated_delivery_minutes"
            ],
            requires_second_confirmation=confirmation.cart_snapshot[
                "requires_second_confirmation"
            ],
        )
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


@mcp_server.tool(name="place_order")
def place_order_tool(
    confirmation_id: UUID,
    high_value_confirmed: bool = False,
) -> OrderResponse:
    try:
        user, db = _get_user()
        order = place_confirmed_order(
            db,
            user,
            confirmation_id,
            high_value_confirmed,
        )
        return OrderResponse.model_validate(order)
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


@mcp_server.tool(name="track_order")
def track_order_tool(order_id: UUID) -> OrderResponse:
    try:
        user, db = _get_user()
        order = get_order(db, user.id, order_id)
        return OrderResponse.model_validate(order)
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


@mcp_server.tool(name="cancel_order")
def cancel_order_tool(order_id: UUID) -> OrderResponse:
    try:
        user, db = _get_user()
        order = cancel_order(db, user.id, order_id)
        return OrderResponse.model_validate(order)
    except (CommerceError, SQLAlchemyError) as exc:
        _raise_tool_error(exc)
    finally:
        if "db" in locals():
            db.close()


mcp_app = mcp_server.streamable_http_app(
    streamable_http_path="/mcp",
    json_response=False,
)
