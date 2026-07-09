"""
BaseAgent — the shared contract every specialized agent inherits from.

Each concrete agent (StudentAgent, FacultyAgent, HODAgent, TPAgent,
AdminAgent, DirectorAgent) provides:
    - agent_key: unique short identifier used for permission checks and
      RAG retrieval scoping
    - display_name / description
    - system_prompt: its own persona and behavioral instructions
    - intent_rules: its own keyword -> tool mapping (IntentRule list)

BaseAgent then builds ITS OWN compiled LangGraph workflow (via
app.workflow.engine.build_agent_graph) and exposes a uniform `run()`
method used by the API layer, regardless of which concrete agent it is.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Callable

from app.repositories.conversation_repo import conversation_repo
from app.services.llm_service import llm_service
from app.tools.permission import tool_registry
from app.workflow.engine import build_agent_graph, run_pipeline

logger = logging.getLogger(__name__)


@dataclass
class IntentRule:
    """Maps a set of trigger keywords to a specific tool + parameter builder."""

    intent: str
    keywords: list[str]
    tool: str
    param_builder: Callable[[str, dict], dict]


class BaseAgent:
    agent_key: str = "base"
    display_name: str = "Base Agent"
    description: str = "Base agent — not directly usable."
    system_prompt: str = "You are a helpful university assistant."
    intent_rules: list[IntentRule] = []

    def __init__(self) -> None:
        self.workflow = build_agent_graph(self)

    # ------------------------------------------------------------------ Info
    def available_tools(self) -> list[str]:
        return [t.name for t in tool_registry.tools_for_agent(self.agent_key)]

    # ------------------------------------------------------------------- Run
    def run(self, message: str, session_id: str | None, context: dict | None) -> dict:
        """Non-streaming: runs the full pipeline and generates a complete response."""
        session_id = session_id or str(uuid.uuid4())
        from app.database import session_scope

        with session_scope() as db:
            history = conversation_repo.get_history(db, session_id)
            conversation_repo.add_turn(db, session_id=session_id, agent=self.agent_key, role="user", content=message)

        state = run_pipeline(self, message=message, session_id=session_id, context=context or {}, history=history)

        direct_response = state.get("direct_response")
        if direct_response:
            # Either the request didn't match this agent's tools and wasn't a
            # genuine knowledge query ("unsupported"), or it was a knowledge
            # query but no relevant context was retrieved. In both cases the
            # LLM must NOT be invoked — it would otherwise be free to answer
            # from its own general knowledge, which we explicitly disallow.
            response_text = direct_response
        else:
            response_text = llm_service.generate(state["final_system_prompt"], message, history)

        with session_scope() as db:
            conversation_repo.add_turn(
                db, session_id=session_id, agent=self.agent_key, role="assistant", content=response_text
            )

        return {
            "agent": self.agent_key,
            "session_id": session_id,
            "response": response_text,
            "tools_used": state.get("tools_used", []),
            "intent": state.get("intent"),
        }

    def run_stream(self, message: str, session_id: str | None, context: dict | None):
        """Streaming: runs the pipeline, then yields response chunks as generated."""
        session_id = session_id or str(uuid.uuid4())
        from app.database import session_scope

        with session_scope() as db:
            history = conversation_repo.get_history(db, session_id)
            conversation_repo.add_turn(db, session_id=session_id, agent=self.agent_key, role="user", content=message)

        state = run_pipeline(self, message=message, session_id=session_id, context=context or {}, history=history)

        direct_response = state.get("direct_response")
        if direct_response:
            # Same short-circuit as run(): never let the LLM generate when
            # the request is unsupported by this agent, or when a knowledge
            # query retrieved no relevant context.
            yield direct_response
            full_response = direct_response
        else:
            collected = []
            for chunk in llm_service.stream(state["final_system_prompt"], message, history):
                collected.append(chunk)
                yield chunk
            full_response = "".join(collected)

        with session_scope() as db:
            conversation_repo.add_turn(
                db, session_id=session_id, agent=self.agent_key, role="assistant", content=full_response
            )