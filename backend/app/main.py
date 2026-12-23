from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine, get_db
from app.mcp_server.auth import MCPAuthenticationMiddleware
from app.mcp_server.server import mcp_app
from app.routes.auth import router as auth_router
from app.routes.commerce import router as commerce_router
from app.routes.genie import router as genie_router
from app.routes.users import router as users_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    async with mcp_app.router.lifespan_context(mcp_app):
        try:
            yield
        finally:
            engine.dispose()

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(MCPAuthenticationMiddleware)

app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(genie_router)
app.include_router(users_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from exc

    return {
        "status": "healthy",
        "database": "connected",
    }


app.mount("/", mcp_app)