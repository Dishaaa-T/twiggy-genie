import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.config import settings
from app.dependencies import get_current_user
from app.models import AppUser
from app.schemas.genie import ChatRequest
from app.services.genie import GeminiAgent


router = APIRouter(prefix="/api/genie", tags=["genie"])

_agent = GeminiAgent(
    api_key=settings.gemini_api_key,
    model=settings.gemini_model,
    fallback_model=settings.gemini_fallback_model,
)


def get_genie_agent() -> GeminiAgent:
    return _agent


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    user: AppUser = Depends(get_current_user),
    agent: GeminiAgent = Depends(get_genie_agent),
):
    async def event_stream():
        async for event in agent.run(
            user=user,
            message=payload.message,
            conversation_id=payload.conversation_id,
        ):
            yield (
                f"event: {event['type']}\n"
                f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
