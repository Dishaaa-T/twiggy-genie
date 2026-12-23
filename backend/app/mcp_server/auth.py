from contextvars import ContextVar
from uuid import UUID

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.database import SessionLocal
from app.services.auth import decode_access_token, get_user_by_id


current_mcp_user_id: ContextVar[UUID | None] = ContextVar(
    "current_mcp_user_id",
    default=None,
)


class MCPAuthenticationMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http" or scope["path"].rstrip("/") != "/mcp":
            await self.app(scope, receive, send)
            return

        if scope["method"] == "OPTIONS":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope["headers"]}
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        if not authorization.startswith("Bearer "):
            await JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
            )(scope, receive, send)
            return

        try:
            user_id = decode_access_token(authorization[7:])
        except RuntimeError:
            await JSONResponse(
                {"detail": "Authentication is not configured"},
                status_code=503,
            )(scope, receive, send)
            return
        except ValueError:
            await JSONResponse(
                {"detail": "Invalid bearer token"},
                status_code=401,
            )(scope, receive, send)
            return

        with SessionLocal() as db:
            user = get_user_by_id(db, user_id)

        if user is None:
            await JSONResponse(
                {"detail": "User not found"},
                status_code=401,
            )(scope, receive, send)
            return

        token = current_mcp_user_id.set(user_id)
        try:
            await self.app(scope, receive, send)
        finally:
            current_mcp_user_id.reset(token)
