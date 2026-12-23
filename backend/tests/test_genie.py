import asyncio
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.models import AppUser
from app.routes.genie import get_genie_agent
from app.services.genie import (
    ConversationState,
    ConversationStore,
    GeminiAgent,
    is_explicit_confirmation,
)


def make_user() -> AppUser:
    return AppUser(
        id=uuid4(),
        email="genie@example.com",
        password_hash="hash",
        full_name="Genie Test",
        diet="veg",
        allergens=["peanuts"],
        default_budget=500,
        city="Pune",
    )


def test_explicit_confirmation_detection():
    assert is_explicit_confirmation("Yes, place the order")
    assert is_explicit_confirmation("Confirm")
    assert not is_explicit_confirmation("No, don't place it")
    assert not is_explicit_confirmation("Find me something spicy")


def test_conversation_store_is_user_isolated():
    store = ConversationStore()
    user_1 = uuid4()
    user_2 = uuid4()
    conversation_id = uuid4()

    state_1 = store.get_or_create(user_1, conversation_id)
    state_2 = store.get_or_create(user_2, conversation_id)

    assert state_1 is not state_2
    assert state_1.user_id == user_1
    assert state_2.user_id == user_2


def test_place_order_requires_explicit_confirmation(monkeypatch):
    agent = GeminiAgent(api_key=None, model="test-model")
    state = ConversationState(
        conversation_id=uuid4(),
        user_id=uuid4(),
        pending_confirmation_id=uuid4(),
    )
    calls = []

    async def fake_call(name, arguments):
        calls.append((name, arguments))
        return SimpleNamespace(
            is_error=False,
            structured_content={},
            content=[],
        )

    monkeypatch.setattr(
        __import__("app.mcp_server.server", fromlist=["mcp_server"]).mcp_server,
        "call_tool",
        fake_call,
    )

    response, success = asyncio.run(
        agent._call_mcp_tool(
            name="place_order",
            arguments={
                "confirmation_id": str(state.pending_confirmation_id)
            },
            state=state,
            explicit_confirmation=False,
        )
    )

    assert not success
    assert "Explicit" in response["error"]
    assert calls == []


def test_place_order_requires_pending_confirmation(monkeypatch):
    agent = GeminiAgent(api_key=None, model="test-model")
    state = ConversationState(
        conversation_id=uuid4(),
        user_id=uuid4(),
        pending_confirmation_id=uuid4(),
    )

    async def fake_call(name, arguments):
        raise AssertionError("MCP tool should not be called")

    monkeypatch.setattr(
        __import__("app.mcp_server.server", fromlist=["mcp_server"]).mcp_server,
        "call_tool",
        fake_call,
    )

    response, success = asyncio.run(
        agent._call_mcp_tool(
            name="place_order",
            arguments={"confirmation_id": str(uuid4())},
            state=state,
            explicit_confirmation=True,
        )
    )

    assert not success
    assert "pending confirmation" in response["error"]


def test_chat_route_streams_sse(monkeypatch):
    class FakeAgent:
        async def run(self, *, user, message, conversation_id):
            yield {"type": "conversation", "conversation_id": str(uuid4())}
            yield {"type": "token", "text": "Hello"}
            yield {"type": "done"}

    from app.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: make_user()
    app.dependency_overrides[get_genie_agent] = lambda: FakeAgent()
    client = TestClient(app)

    try:
        response = client.post(
            "/api/genie/chat",
            json={"message": "Find vegetarian food"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: conversation" in response.text
    assert "event: token" in response.text
    assert "event: done" in response.text
