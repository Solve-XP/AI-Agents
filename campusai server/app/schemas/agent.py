"""Pydantic schemas describing agent metadata for the /agents endpoint."""
from __future__ import annotations

from pydantic import BaseModel


class AgentInfo(BaseModel):
    key: str
    display_name: str
    description: str
    tools: list[str]
