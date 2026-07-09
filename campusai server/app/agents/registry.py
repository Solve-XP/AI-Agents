"""
Agent Registry.

Central place where all six agents are instantiated once (each building
its own LangGraph workflow) and looked up by key from the API layer.
"""
from __future__ import annotations

import logging

from app.agents.admin_agent import AdminAgent
from app.agents.base_agent import BaseAgent
from app.agents.director_agent import DirectorAgent
from app.agents.faculty_agent import FacultyAgent
from app.agents.hod_agent import HODAgent
from app.agents.student_agent import StudentAgent
from app.agents.tp_agent import TPAgent
from app.tools.bootstrap import bootstrap_tools

logger = logging.getLogger(__name__)


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        bootstrap_tools()
        self._agents = {
            "student": StudentAgent(),
            "faculty": FacultyAgent(),
            "hod": HODAgent(),
            "tp": TPAgent(),
            "admin": AdminAgent(),
            "director": DirectorAgent(),
        }
        self._initialized = True
        logger.info("Initialized %d agents: %s", len(self._agents), list(self._agents.keys()))

    def get(self, agent_key: str) -> BaseAgent | None:
        self.initialize()
        return self._agents.get(agent_key)

    def all_agents(self) -> list[BaseAgent]:
        self.initialize()
        return list(self._agents.values())


agent_registry = AgentRegistry()
