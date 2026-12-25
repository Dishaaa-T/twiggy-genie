import asyncio

from fastapi.testclient import TestClient

from app.main import app
from app.mcp_server.server import mcp_server
from app.services.commerce import snapshot_from_preview


def test_mcp_endpoint_requires_bearer_token():
    response = TestClient(app).post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        },
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Bearer token required"}


def test_mcp_tools_are_registered():
    tools = asyncio.run(mcp_server.list_tools())
    names = {tool.name for tool in tools}

    assert names == {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }


def test_mcp_place_order_requires_confirmation_id():
    tools = asyncio.run(mcp_server.list_tools())
    place_order = next(tool for tool in tools if tool.name == "place_order")

    assert place_order.input_schema["required"] == ["confirmation_id"]
    assert place_order.input_schema["properties"]["confirmation_id"]["format"] == "uuid"
    assert "high_value_confirmed" in place_order.input_schema["properties"]


def test_confirmation_snapshot_is_stable():
    preview = {
        "cart_id": "a0000000-0000-0000-0000-000000000001",
        "restaurant_id": "R001",
        "address_id": "a0000000-0000-0000-0000-000000000002",
        "items": [
            type(
                "Item",
                (),
                {
                    "dish_id": "D0001",
                    "quantity": 2,
                    "special_instructions": "No onion",
                },
            )()
        ],
        "subtotal": "500",
        "delivery_fee": "0",
        "total": "500",
        "estimated_delivery_minutes": 35,
        "requires_second_confirmation": False,
    }

    snapshot = snapshot_from_preview(preview)

    assert snapshot["cart_id"] == preview["cart_id"]
    assert snapshot["address_id"] == preview["address_id"]
    assert snapshot["items"][0]["quantity"] == 2
    assert snapshot["total"] == "500"
