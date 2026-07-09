"""
Tool Registry + Permission Layer.

This is the enforcement point in the layered architecture:

    Workflow Engine -> Permission Layer -> Tool Registry -> Tools

Every tool in the system is registered exactly once in `TOOL_REGISTRY`
with the single agent that owns it, or as "shared" if every agent may
call it. `PermissionLayer.check` is the ONLY function in the codebase
allowed to decide whether an agent may execute a given tool — agents
and the workflow engine never bypass it.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

ToolFunc = Callable[[Session, dict], dict]


@dataclass
class Tool:
    name: str
    description: str
    owner: str  # agent key that owns this tool, or "shared"
    func: ToolFunc


class ToolRegistry:
    """Central registry of every tool in the system."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def tools_for_agent(self, agent_key: str) -> list[Tool]:
        """Return every tool an agent is permitted to see: its own + shared."""
        return [t for t in self._tools.values() if t.owner in (agent_key, "shared")]

    def all_tools(self) -> list[Tool]:
        return list(self._tools.values())


tool_registry = ToolRegistry()


class PermissionDeniedError(Exception):
    pass


class PermissionLayer:
    """Enforces that an agent can only execute tools it owns or shared tools."""

    def check(self, agent_key: str, tool_name: str) -> Tool:
        tool = tool_registry.get(tool_name)
        if tool is None:
            raise PermissionDeniedError(f"Tool '{tool_name}' does not exist")
        if tool.owner not in (agent_key, "shared"):
            logger.warning(
                "Permission denied: agent=%s attempted to execute tool=%s owned by %s",
                agent_key,
                tool_name,
                tool.owner,
            )
            raise PermissionDeniedError(
                f"Agent '{agent_key}' is not permitted to execute tool '{tool_name}' "
                f"(owned by '{tool.owner}')"
            )
        return tool


permission_layer = PermissionLayer()
