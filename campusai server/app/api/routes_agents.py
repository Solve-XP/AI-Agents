"""GET /agents — lists all six agents, their descriptions, and available tools."""
from __future__ import annotations

from fastapi import APIRouter

from app.agents.registry import agent_registry
from app.schemas.agent import AgentInfo

router = APIRouter(tags=["agents"])


@router.get("/agents", response_model=list[AgentInfo])
def list_agents() -> list[AgentInfo]:
    agents = agent_registry.all_agents()
    return [
        AgentInfo(
            key=agent.agent_key,
            display_name=agent.display_name,
            description=agent.description,
            tools=agent.available_tools(),
        )
        for agent in agents
    ]
