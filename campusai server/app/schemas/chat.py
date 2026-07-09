"""Pydantic schemas for the /chat and /chat/stream endpoints."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

AgentName = Literal["student", "faculty", "hod", "tp", "admin", "director"]


class ChatRequest(BaseModel):
    agent: AgentName = Field(..., description="Which specialized agent to route the request to")
    message: str = Field(..., min_length=1, description="The user's natural language message")
    session_id: str | None = Field(
        default=None, description="Optional session id to maintain conversation continuity"
    )
    context: dict[str, Any] | None = Field(
        default=None,
        description="Optional caller-supplied identifiers, e.g. {'student_id': 12}",
    )


class ToolCallTrace(BaseModel):
    tool_name: str
    input: dict[str, Any]
    output_summary: str


class ChatResponse(BaseModel):
    agent: AgentName
    session_id: str
    response: str
    tools_used: list[ToolCallTrace] = Field(default_factory=list)
    intent: str | None = None
