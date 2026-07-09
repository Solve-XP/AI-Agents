"""POST /chat and POST /chat/stream — the primary agent interaction endpoints."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.agents.registry import agent_registry
from app.schemas.chat import ChatRequest, ChatResponse, ToolCallTrace

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    agent = agent_registry.get(request.agent)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Unknown agent '{request.agent}'")

    result = agent.run(request.message, request.session_id, request.context)
    return ChatResponse(
        agent=result["agent"],
        session_id=result["session_id"],
        response=result["response"],
        tools_used=[ToolCallTrace(**t) for t in result["tools_used"]],
        intent=result.get("intent"),
    )


@router.post("/chat/stream")
def chat_stream(request: ChatRequest) -> StreamingResponse:
    agent = agent_registry.get(request.agent)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Unknown agent '{request.agent}'")

    def token_generator():
        for chunk in agent.run_stream(request.message, request.session_id, request.context):
            yield chunk

    return StreamingResponse(token_generator(), media_type="text/plain")
