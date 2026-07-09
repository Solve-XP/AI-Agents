"""
Workflow Engine.

Implements the pipeline every agent request goes through:

    Load Agent -> Detect Intent -> Resolve Tool -> Permission Check
    -> Execute Tool -> Generate Response

Each of the 6 agents builds its OWN compiled LangGraph StateGraph via
`build_agent_graph(agent)`, parameterized with that agent's system
prompt, intent rules, and agent_key. No SQL appears here — database
access happens only inside tool functions (via repositories) and the
DB session is opened/closed inside the `execute_tool` node.

This module sits directly below the Permission Layer / Tool Registry
in the layered architecture:

    FastAPI -> Workflow Engine -> Permission Layer -> Tool Registry -> Tools
    -> Services -> Repositories -> Database
"""
from __future__ import annotations

import logging
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.database import SessionLocal
from app.repositories.placement_repo import placement_repo
from app.repositories.university_repo import university_repo
from app.tools.permission import PermissionDeniedError, permission_layer

logger = logging.getLogger(__name__)

# Generic knowledge/document-lookup signals. A message that doesn't match any
# of the current agent's own intents is routed to `rag_search` ONLY if it
# looks like a genuine knowledge/document query (syllabus, notes, policy,
# etc.) — never as a silent catch-all for anything else.
KNOWLEDGE_KEYWORDS = [
    "syllabus", "course notes", "notes", "handbook", "policy", "policies",
    "notice", "notices", "explain", "circular", "circulars", "document",
    "documents", "brochure", "guideline", "guidelines", "reference material",
    "study material", "unit", "chapter", "curriculum document", "faq",
]

UNSUPPORTED_MESSAGE = "I am not able to perform this task using the current agent."
NO_CONTEXT_MESSAGE = "I couldn't find any relevant information using the current agent."

# Explicit document/resource -> owning-agent-scope hints. This is checked
# BEFORE a message is allowed to become a generic "knowledge_query" (and
# therefore before rag_search is ever considered). If the message names a
# specific document/resource that belongs to a DIFFERENT agent than the one
# handling the request, the request is refused immediately — RAG is never
# invoked, so there's no chance of it "correctly finding nothing" for what is
# actually a cross-agent request. If the named document belongs to the
# current agent (or is shared), the request proceeds to rag_search as usual.
#
# Ordered longest-phrase-first so a specific phrase (e.g. "faculty handbook")
# is matched before a shorter, more generic one could apply.
_DOCUMENT_SCOPE_HINTS: list[tuple[str, str]] = sorted(
    [
        ("faculty handbook", "faculty"),
        ("placement notices", "tp"),
        ("placement notice", "tp"),
        ("company eligibility", "tp"),
        ("curriculum policy", "hod"),
        ("department report", "hod"),
        ("faculty workload", "hod"),
        ("executive briefing", "director"),
        ("academic polic", "shared"),  # matches "academic policy" / "academic policies"
        ("university notice", "shared"),
        ("syllabus", "student"),
        ("student master", "admin"),
        ("faculty master", "admin"),
        ("circular", "admin"),
    ],
    key=lambda pair: len(pair[0]),
    reverse=True,
)


def _detect_document_owner(message: str) -> str | None:
    """Return the agent scope that owns the document/resource named in the
    message, or None if the message doesn't name a specific known document."""
    for phrase, scope in _DOCUMENT_SCOPE_HINTS:
        if phrase in message:
            return scope
    return None


class AgentState(TypedDict, total=False):
    agent_key: str
    message: str
    session_id: str
    context: dict[str, Any]
    history: list[dict]
    intent: str
    tool_name: str | None
    tool_params: dict
    tool_result: dict | None
    tool_error: str | None
    tools_used: list[dict]
    rag_context: str
    final_system_prompt: str
    direct_response: str | None
    missing_params: list[str]


def _load_agent_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        state["agent_key"] = agent.agent_key
        state.setdefault("tools_used", [])
        logger.debug("Loaded agent '%s' for session %s", agent.agent_key, state.get("session_id"))
        return state

    return node


def _resolve_entity_references(params: dict) -> dict:
    """
    Resolve human-friendly identifiers the caller supplied (in free text or
    in `context`) into the numeric database IDs the tools actually require:

        roll_number   -> student_id
        subject_code  -> subject_id
        employee_code -> faculty_id
        company_name  -> company_id

    A lookup only runs for a key that's present while its corresponding
    `*_id` is still missing, so an explicit ID the caller already supplied
    is never overridden. This is what lets a faculty member say "enter
    marks for CSE2201" and have the tool receive a real `student_id`
    instead of crashing on a missing key.
    """
    needs_student = bool(params.get("roll_number")) and not params.get("student_id")
    needs_subject = bool(params.get("subject_code")) and not params.get("subject_id")
    needs_faculty = bool(params.get("employee_code")) and not params.get("faculty_id")
    needs_company = bool(params.get("company_name")) and not params.get("company_id")

    if not (needs_student or needs_subject or needs_faculty or needs_company):
        return params

    db = SessionLocal()
    try:
        if needs_student:
            student = university_repo.get_student_by_roll(db, params["roll_number"])
            if student:
                params["student_id"] = student.id
        if needs_subject:
            subject = university_repo.get_subject_by_code(db, params["subject_code"])
            if subject:
                params["subject_id"] = subject.id
        if needs_faculty:
            faculty = university_repo.get_faculty_by_code(db, params["employee_code"])
            if faculty:
                params["faculty_id"] = faculty.id
        if needs_company:
            company = placement_repo.get_company_by_name(db, params["company_name"])
            if company:
                params["company_id"] = company.id
    finally:
        db.close()
    return params


# Parameters each of these tools needs in order to execute. If any are still
# missing after entity resolution, the tool is NOT invoked — the user is
# asked for the missing values instead of the tool raising a KeyError.
REQUIRED_TOOL_PARAMS: dict[str, list[str]] = {
    "enter_marks": ["student_id", "subject_id", "exam_type", "marks_obtained", "faculty_id"],
    "mark_attendance": ["student_id", "subject_id", "status", "faculty_id"],
    "bulk_mark_attendance": ["subject_id", "records", "faculty_id"],
    "create_assignment": ["subject_id", "title", "description", "due_date", "faculty_id"],
    "upload_study_material": ["subject_id", "title", "file_path", "faculty_id"],
    "create_lesson_plan": ["subject_id", "title", "faculty_id"],
}

FRIENDLY_PARAM_NAMES: dict[str, str] = {
    "student_id": "the student's roll number (e.g. CSE2201)",
    "roll_number": "the student's roll number",
    "subject_id": "the subject code (e.g. CS501)",
    "subject_code": "the subject code",
    "faculty_id": "your faculty ID",
    "exam_type": "the exam type (e.g. internal1, internal2, midterm, final)",
    "marks_obtained": "the marks obtained",
    "max_marks": "the maximum marks",
    "status": "the attendance status (present/absent)",
    "date": "the date (YYYY-MM-DD)",
    "title": "a title",
    "description": "a description",
    "due_date": "the due date (YYYY-MM-DD)",
    "file_path": "the file path or reference for the material",
    "records": "the list of student attendance records",
}


def _missing_required_params(tool_name: str, params: dict) -> list[str]:
    required = REQUIRED_TOOL_PARAMS.get(tool_name)
    if not required:
        return []
    return [key for key in required if not params.get(key)]


def _friendly_missing_params_message(missing: list[str]) -> str:
    friendly = [FRIENDLY_PARAM_NAMES.get(p, p) for p in missing]
    if len(friendly) == 1:
        needed = friendly[0]
    elif len(friendly) == 2:
        needed = f"{friendly[0]} and {friendly[1]}"
    else:
        needed = ", ".join(friendly[:-1]) + f", and {friendly[-1]}"
    return f"I can help with that, but I still need {needed} before I can proceed. Could you provide that?"


def _detect_intent_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        message = state["message"].lower()
        matched_intent = None

        # 1. Does this match one of THIS agent's own supported intents/tools?
        for rule in agent.intent_rules:
            if any(keyword in message for keyword in rule.keywords):
                matched_intent = rule.intent
                break

        # 2. Not an agent-specific action. First check whether the message
        #    names a SPECIFIC document/resource with a known owner:
        #      - owned by this agent (or shared) -> genuine knowledge query
        #      - owned by a different agent -> refuse immediately, never
        #        reaching rag_search at all.
        #    Only if no specific document is named do we fall back to the
        #    generic knowledge-lookup keywords (syllabus, notes, policy,
        #    notice, explain, etc.) to decide whether this is a knowledge
        #    query scoped to this agent's own documents.
        if matched_intent is None:
            owner_scope = _detect_document_owner(message)
            if owner_scope is not None:
                if owner_scope in (agent.agent_key, "shared"):
                    matched_intent = "knowledge_query"
                else:
                    matched_intent = "unsupported"
            elif any(keyword in message for keyword in KNOWLEDGE_KEYWORDS):
                matched_intent = "knowledge_query"

        # 3. Otherwise the request doesn't belong to this agent at all (e.g.
        #    it's a task owned by a different agent) — no tool is executed.
        if matched_intent is None:
            matched_intent = "unsupported"

        state["intent"] = matched_intent
        logger.debug("Detected intent '%s' for agent '%s'", matched_intent, agent.agent_key)
        return state

    return node


def _resolve_tool_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        intent = state["intent"]

        if intent == "knowledge_query":
            state["tool_name"] = "rag_search"
            state["tool_params"] = {
                "query": state["message"],
                "agent_scope": agent.agent_key,
            }
            state["missing_params"] = []
            return state

        if intent == "unsupported":
            # The request doesn't match this agent's tools and isn't a
            # genuine knowledge/document query — do NOT execute rag_search
            # or any other tool.
            state["tool_name"] = None
            state["tool_params"] = {}
            state["missing_params"] = []
            return state

        rule = next((r for r in agent.intent_rules if r.intent == intent), None)
        if rule is None:
            # Defensive fallback only — detect_intent should never produce an
            # intent that isn't one of the agent's own rules, "knowledge_query",
            # or "unsupported". If it somehow does, treat it as unsupported
            # rather than silently running rag_search.
            state["tool_name"] = None
            state["tool_params"] = {}
            state["intent"] = "unsupported"
            state["missing_params"] = []
            return state

        params = rule.param_builder(state["message"], state.get("context") or {})
        params["agent_scope"] = agent.agent_key
        params.setdefault("faculty_id", (state.get("context") or {}).get("faculty_id"))

        # Resolve human-friendly identifiers (roll number, subject code, etc.)
        # into the numeric IDs the tool actually needs.
        params = _resolve_entity_references(params)

        state["tool_name"] = rule.tool
        state["tool_params"] = params
        state["missing_params"] = _missing_required_params(rule.tool, params)
        return state

    return node


def _permission_check_node() -> Any:
    def node(state: AgentState) -> AgentState:
        if state.get("tool_name") is None or state.get("missing_params"):
            # Either "unsupported" (no tool at all) or a real tool that's
            # still missing required parameters — both are handled entirely
            # in the generate-response step without ever touching the
            # registry or executing anything.
            state["tool_error"] = None
            return state
        try:
            permission_layer.check(state["agent_key"], state["tool_name"])
            state["tool_error"] = None
        except PermissionDeniedError as exc:
            state["tool_error"] = str(exc)
            logger.warning("Permission check failed: %s", exc)
        return state

    return node


def _execute_tool_node() -> Any:
    def node(state: AgentState) -> AgentState:
        if state.get("tool_error"):
            state["tool_result"] = None
            return state

        if state.get("tool_name") is None or state.get("missing_params"):
            # "unsupported" intent, or a tool still missing required
            # parameters — nothing to execute either way.
            state["tool_result"] = None
            return state

        from app.tools.permission import tool_registry

        tool = tool_registry.get(state["tool_name"])
        db = SessionLocal()
        try:
            result = tool.func(db, state["tool_params"])
            db.commit()
            state["tool_result"] = result
            state["tools_used"].append(
                {
                    "tool_name": state["tool_name"],
                    "input": {k: v for k, v in state["tool_params"].items() if k != "agent_scope"},
                    "output_summary": _summarize(result),
                }
            )
            if state["tool_name"] == "rag_search":
                state["rag_context"] = result.get("context", "")
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            logger.error("Tool execution failed for '%s': %s", state["tool_name"], exc)
            state["tool_error"] = f"Tool execution failed: {exc}"
            state["tool_result"] = None
        finally:
            db.close()
        return state

    return node


def _summarize(result: dict) -> str:
    if not isinstance(result, dict):
        return str(result)[:200]
    keys = list(result.keys())[:4]
    return f"Returned fields: {', '.join(keys)}" if keys else "No data returned"


def _build_generation_prompt_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        intent = state.get("intent")

        if intent == "unsupported":
            # Doesn't match this agent's tools and isn't a knowledge/document
            # query — never touched a tool, never touches the LLM.
            state["direct_response"] = UNSUPPORTED_MESSAGE
            return state

        if intent == "knowledge_query":
            results = (state.get("tool_result") or {}).get("results") or []
            if not results:
                # No relevant chunks retrieved — do NOT let the LLM answer
                # from its own knowledge. Return the fixed message instead.
                state["direct_response"] = NO_CONTEXT_MESSAGE
                return state

            # Relevant context WAS retrieved: build a strict RAG-only prompt
            # that forbids the LLM from adding anything beyond that context.
            parts = [
                agent.system_prompt,
                "\nSTRICT RAG MODE: Answer the user's question using ONLY the "
                "retrieved context below. Do not use any outside knowledge, "
                "and do not fill in gaps from what you already know. If the "
                "context only partially covers the question, answer what it "
                "supports and say what is not covered — never fabricate.",
                f"\nRetrieved context:\n{state['tool_result'].get('context', '')}",
            ]
            state["final_system_prompt"] = "\n".join(parts)
            return state

        if state.get("missing_params"):
            # A real, permitted tool was matched, but required parameters
            # are still missing after entity resolution (e.g. no roll
            # number/subject code could be resolved, or fields like marks or
            # exam type were never supplied). Ask the user instead of
            # letting the tool raise an exception.
            state["direct_response"] = _friendly_missing_params_message(state["missing_params"])
            return state

        # Normal tool-backed intent (owned by this agent).
        parts = [agent.system_prompt]
        if state.get("tool_error"):
            parts.append(
                f"\nNOTE: A tool call failed or was denied: {state['tool_error']}. "
                "Apologize briefly and explain you could not complete that specific request."
            )
        elif state.get("tool_result") is not None:
            parts.append(f"\nRelevant data retrieved for this request:\n{state['tool_result']}")
        state["final_system_prompt"] = "\n".join(parts)
        return state

    return node


def build_agent_graph(agent):
    """Compile and return a LangGraph StateGraph for the given agent instance."""
    graph = StateGraph(AgentState)
    graph.add_node("load_agent", _load_agent_node(agent))
    graph.add_node("detect_intent", _detect_intent_node(agent))
    graph.add_node("resolve_tool", _resolve_tool_node(agent))
    graph.add_node("permission_check", _permission_check_node())
    graph.add_node("execute_tool", _execute_tool_node())
    graph.add_node("build_prompt", _build_generation_prompt_node(agent))

    graph.set_entry_point("load_agent")
    graph.add_edge("load_agent", "detect_intent")
    graph.add_edge("detect_intent", "resolve_tool")
    graph.add_edge("resolve_tool", "permission_check")
    graph.add_edge("permission_check", "execute_tool")
    graph.add_edge("execute_tool", "build_prompt")
    graph.add_edge("build_prompt", END)

    return graph.compile()


def run_pipeline(agent, *, message: str, session_id: str, context: dict, history: list[dict]) -> AgentState:
    """Run the compiled graph through the 'build_prompt' step (everything before LLM generation)."""
    initial_state: AgentState = {
        "message": message,
        "session_id": session_id,
        "context": context or {},
        "history": history or [],
        "tools_used": [],
    }
    compiled = agent.workflow
    final_state = compiled.invoke(initial_state)
    return final_state