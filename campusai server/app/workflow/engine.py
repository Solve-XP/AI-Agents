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

Multi-turn slot-filling: each agent's compiled graph is checkpointed with
LangGraph's MemorySaver, keyed by `session_id` as the thread id. When a
tool is matched but required parameters are still missing, the engine
remembers which tool and which parameters it already has (`awaiting_tool` /
`collected_params`) as part of the checkpointed state. The NEXT message in
the same session is then treated as the answer to the single outstanding
question, rather than a fresh command, until every required parameter has
been collected.
"""
from __future__ import annotations

import logging
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.agents.nlu_utils import (
    ID_TO_FRIENDLY_KEY,
    extract_single_field,
    looks_like_calculation,
    phrase_matches,
)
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

# Phrases that abandon a pending multi-turn tool call ("cancel", "never mind",
# etc.) rather than being interpreted as the answer to our follow-up question.
CANCEL_KEYWORDS = ["cancel", "never mind", "nevermind", "stop this", "start over", "forget it"]

UNSUPPORTED_MESSAGE = "I am not able to perform this task using the current agent."
NO_CONTEXT_MESSAGE = "I couldn't find any relevant information using the current agent."
CANCELLED_MESSAGE = "Okay, I've cancelled that. What would you like to do instead?"
CALCULATION_FAILED_MESSAGE = (
    "I couldn't work out that calculation. Could you rephrase it, e.g. "
    "'20 times 2', 'divide 100 by 4', '10 percent of 500', or 'square root of 25'?"
)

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


def _detect_document_owner(lower_message: str) -> str | None:
    """Return the agent scope that owns the document/resource named in the
    message, or None if the message doesn't name a specific known document."""
    for phrase, scope in _DOCUMENT_SCOPE_HINTS:
        if phrase in lower_message:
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
    awaiting_tool: str | None
    collected_params: dict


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

        roll_number     -> student_id
        subject_code    -> subject_id
        employee_code   -> faculty_id
        company_name    -> company_id
        department_code -> department_id

    A lookup only runs for a key that's present while its corresponding
    `*_id` is still missing, so an explicit ID the caller already supplied
    is never overridden. This is what lets a faculty member say "enter
    marks for CSE2201" and have the tool receive a real `student_id`
    instead of crashing on a missing key. All lookups are case-insensitive
    (see the repository layer).
    """
    needs_student = bool(params.get("roll_number")) and not params.get("student_id")
    needs_subject = bool(params.get("subject_code")) and not params.get("subject_id")
    needs_faculty = bool(params.get("employee_code")) and not params.get("faculty_id")
    needs_company = bool(params.get("company_name")) and not params.get("company_id")
    needs_department = bool(params.get("department_code")) and not params.get("department_id")

    if not (needs_student or needs_subject or needs_faculty or needs_company or needs_department):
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
        if needs_department:
            department = university_repo.get_department_by_code(db, params["department_code"])
            if department:
                params["department_id"] = department.id
    finally:
        db.close()
    return params


# Parameters each of these tools needs in order to execute. If any are still
# missing after entity resolution, the tool is NOT invoked — the user is
# asked for the missing values (one at a time) instead of the tool raising
# a KeyError.
REQUIRED_TOOL_PARAMS: dict[str, list[str]] = {
    "enter_marks": ["student_id", "subject_id", "exam_type", "marks_obtained", "faculty_id"],
    "mark_attendance": ["student_id", "subject_id", "status", "faculty_id"],
    "bulk_mark_attendance": ["subject_id", "records", "faculty_id"],
    "create_assignment": ["subject_id", "title", "description", "due_date", "faculty_id"],
    "upload_study_material": ["subject_id", "title", "file_path", "faculty_id"],
    "create_lesson_plan": ["subject_id", "title", "faculty_id"],
    "create_student": ["roll_number", "name", "email", "department_id"],
    "create_faculty": ["employee_code", "name", "email", "department_id"],
    "create_placement_drive": ["company_id", "role_title", "package_lpa", "drive_date", "registration_deadline"],
    "schedule_interview": ["drive_id", "student_id", "round_name", "scheduled_at"],
    "post_department_notice": ["title", "body", "department_id"],
    "post_university_notice": ["title", "body"],
    "create_timetable_entry": [
        "department_id", "semester", "day_of_week", "period_number",
        "start_time", "end_time", "subject_id", "faculty_id", "room",
    ],
}

FRIENDLY_PARAM_NAMES: dict[str, str] = {
    "student_id": "the student's roll number (e.g. CSE2201)",
    "roll_number": "the student's roll number",
    "subject_id": "the subject code (e.g. CS501)",
    "subject_code": "the subject code",
    "faculty_id": "your faculty ID or employee code",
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
    "company_id": "the company name",
    "role_title": "the job role/title",
    "package_lpa": "the package (in LPA)",
    "drive_date": "the drive date",
    "registration_deadline": "the registration deadline",
    "drive_id": "the placement drive ID",
    "round_name": "the interview round (e.g. aptitude, technical, hr)",
    "scheduled_at": "the interview date/time",
    "interview_id": "the interview ID",
    "result": "the result (e.g. selected, pass, fail)",
    "department_id": "the department code (e.g. CSE)",
    "body": "the notice text",
    "day_of_week": "the day of the week",
    "period_number": "the period number",
    "start_time": "the start time",
    "end_time": "the end time",
    "room": "the room",
    "name": "a name",
    "email": "an email address",
    "semester": "the semester",
    "academic_year": "the academic year (e.g. 2026-27)",
}

FIELD_QUESTIONS: dict[str, str] = {
    "student_id": "Which student is this for? Please share their roll number (e.g. CSE2201).",
    "subject_id": "Which subject is this for? Please share the subject code (e.g. CS501).",
    "faculty_id": "Could you confirm your faculty ID or employee code?",
    "exam_type": "Which exam is this for? (e.g. Internal 1, Internal 2, Midterm, Final)",
    "marks_obtained": "What marks were obtained?",
    "max_marks": "What is the maximum marks for this exam? (defaults to 100 if not specified)",
    "status": "What is the attendance status — present or absent?",
    "date": "What date should I use? (e.g. today, tomorrow, or YYYY-MM-DD)",
    "due_date": "What is the due date? (e.g. tomorrow, next Monday, or YYYY-MM-DD)",
    "title": "What title should I use?",
    "description": "Please provide a brief description.",
    "file_path": "Please provide the file name or reference for the material.",
    "records": "Please provide the attendance records for the class.",
    "company_id": "Which company is this for?",
    "role_title": "What is the job role/title for this drive?",
    "package_lpa": "What is the package being offered (in LPA)?",
    "drive_date": "What date is the placement drive on?",
    "registration_deadline": "What is the registration deadline for this drive?",
    "drive_id": "Which placement drive is this for? Please provide the drive ID.",
    "round_name": "Which interview round is this? (e.g. aptitude, technical, hr)",
    "scheduled_at": "When should the interview be scheduled? (e.g. tomorrow, next Monday, or an exact date)",
    "interview_id": "Which interview should I update? Please provide the interview ID.",
    "result": "What is the result? (e.g. selected, pass, fail)",
    "department_id": "Which department? Please provide the department code (e.g. CSE).",
    "body": "What should the notice say?",
    "day_of_week": "Which day of the week? (e.g. Monday)",
    "period_number": "Which period number?",
    "start_time": "What is the start time? (e.g. 09:00)",
    "end_time": "What is the end time? (e.g. 09:50)",
    "room": "Which room should I use?",
    "roll_number": "What is the student's roll number?",
    "name": "What name should I use?",
    "email": "What email address should I use?",
    "semester": "Which semester?",
    "academic_year": "Which academic year? (e.g. 2026-27)",
}


def _missing_required_params(tool_name: str, params: dict) -> list[str]:
    required = REQUIRED_TOOL_PARAMS.get(tool_name)
    if not required:
        return []
    return [key for key in required if not params.get(key)]


def _next_field_question(field: str) -> str:
    return FIELD_QUESTIONS.get(field) or f"Could you provide {FRIENDLY_PARAM_NAMES.get(field, field)}?"


def _detect_intent_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        lower_message = state["message"].lower()

        # 1. Cancel a pending multi-turn action, if any.
        if state.get("awaiting_tool") and any(kw in lower_message for kw in CANCEL_KEYWORDS):
            state["awaiting_tool"] = None
            state["collected_params"] = {}
            state["intent"] = "cancelled"
            return state

        # 2. Does this match one of THIS agent's own supported intents/tools?
        #    A fresh, explicit agent action always takes priority over a
        #    pending multi-turn continuation.
        for rule in agent.intent_rules:
            if any(phrase_matches(keyword, lower_message) for keyword in rule.keywords):
                state["intent"] = rule.intent
                state["awaiting_tool"] = None
                state["collected_params"] = {}
                return state

        # 3. Is this a natural-language calculation? (shared calculator tool,
        #    available to every agent.)
        if looks_like_calculation(lower_message):
            state["intent"] = "calculation"
            state["awaiting_tool"] = None
            state["collected_params"] = {}
            return state

        # 4. Continuation of a pending multi-turn tool call — UNLESS the new
        #    message clearly looks like an unrelated knowledge/document
        #    request, in which case the pending action is abandoned rather
        #    than misinterpreted as an answer to our follow-up question.
        if state.get("awaiting_tool"):
            owner_scope = _detect_document_owner(lower_message)
            looks_like_knowledge = owner_scope is not None or any(
                kw in lower_message for kw in KNOWLEDGE_KEYWORDS
            )
            if not looks_like_knowledge:
                state["intent"] = "__continue__"
                return state
            state["awaiting_tool"] = None
            state["collected_params"] = {}

        # 5. Not an agent-specific action and not a continuation — check
        #    document ownership before falling back to generic
        #    knowledge-lookup keywords.
        owner_scope = _detect_document_owner(lower_message)
        if owner_scope is not None:
            state["intent"] = "knowledge_query" if owner_scope in (agent.agent_key, "shared") else "unsupported"
            return state
        if any(keyword in lower_message for keyword in KNOWLEDGE_KEYWORDS):
            state["intent"] = "knowledge_query"
            return state

        state["intent"] = "unsupported"
        return state

    return node


def _resolve_tool_node(agent) -> Any:
    def node(state: AgentState) -> AgentState:
        intent = state["intent"]

        if intent == "cancelled":
            state["tool_name"] = None
            state["tool_params"] = {}
            state["missing_params"] = []
            return state

        if intent == "calculation":
            state["tool_name"] = "calculator"
            state["tool_params"] = {
                "mode": "natural_language",
                "expression": state["message"],
                "agent_scope": agent.agent_key,
            }
            state["missing_params"] = []
            return state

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

        if intent == "__continue__":
            # Multi-turn slot-filling: fill in exactly the ONE field we were
            # waiting for, using the new message as its answer.
            tool_name = state["awaiting_tool"]
            params = dict(state.get("collected_params") or {})
            missing_before = _missing_required_params(tool_name, params)
            if missing_before:
                next_field = missing_before[0]
                value = extract_single_field(next_field, state["message"])
                if value is not None:
                    friendly_key = ID_TO_FRIENDLY_KEY.get(next_field)
                    if friendly_key and not isinstance(value, int):
                        # Store as the friendly identifier (roll_number,
                        # subject_code, employee_code, company_name,
                        # department_code) so entity resolution below
                        # converts it the same way a fresh request would.
                        params[friendly_key] = value
                    else:
                        params[next_field] = value
            params["agent_scope"] = agent.agent_key
            params = _resolve_entity_references(params)

            state["tool_name"] = tool_name
            state["tool_params"] = params
            state["missing_params"] = _missing_required_params(tool_name, params)
            if state["missing_params"]:
                state["awaiting_tool"] = tool_name
                state["collected_params"] = params
            else:
                state["awaiting_tool"] = None
                state["collected_params"] = {}
            return state

        rule = next((r for r in agent.intent_rules if r.intent == intent), None)
        if rule is None:
            # Defensive fallback only — detect_intent should never produce an
            # intent that isn't one of the agent's own rules, "knowledge_query",
            # "calculation", "cancelled", "__continue__", or "unsupported". If
            # it somehow does, treat it as unsupported rather than silently
            # running rag_search.
            state["tool_name"] = None
            state["tool_params"] = {}
            state["intent"] = "unsupported"
            state["missing_params"] = []
            return state

        params = rule.param_builder(state["message"], state.get("context") or {})
        params["agent_scope"] = agent.agent_key
        params.setdefault("faculty_id", (state.get("context") or {}).get("faculty_id"))

        # Resolve human-friendly identifiers (roll number, subject code,
        # employee code, company name, department code) into the numeric
        # IDs the tool actually needs.
        params = _resolve_entity_references(params)

        state["tool_name"] = rule.tool
        state["tool_params"] = params
        state["missing_params"] = _missing_required_params(rule.tool, params)
        if state["missing_params"]:
            # Remember exactly what we have so far so the NEXT message in
            # this session can supply the next missing value instead of
            # being (mis)treated as a brand-new command.
            state["awaiting_tool"] = rule.tool
            state["collected_params"] = params
        else:
            state["awaiting_tool"] = None
            state["collected_params"] = {}
        return state

    return node


def _permission_check_node() -> Any:
    def node(state: AgentState) -> AgentState:
        if state.get("tool_name") is None or state.get("missing_params"):
            # Either no tool at all ("unsupported"/"cancelled") or a real
            # tool that's still missing required parameters — both are
            # handled entirely in the generate-response step without ever
            # touching the registry or executing anything.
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
            # Nothing to execute either way.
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
        # Reset every turn — direct_response is a checkpointed field, so
        # without this a stale value from an earlier turn (e.g. a previous
        # follow-up question) could otherwise leak into a turn that's meant
        # to use LLM generation instead (final_system_prompt) further down.
        state["direct_response"] = None

        intent = state.get("intent")

        if intent == "cancelled":
            state["direct_response"] = CANCELLED_MESSAGE
            return state

        if intent == "calculation":
            if state.get("tool_error"):
                state["direct_response"] = CALCULATION_FAILED_MESSAGE
            else:
                result = (state.get("tool_result") or {}).get("result")
                state["direct_response"] = f"The result is {result}."
            return state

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
            # are still missing after entity resolution. Ask for exactly
            # ONE missing value at a time, remembering what's already been
            # collected (via awaiting_tool/collected_params) so the next
            # message in this session answers this question rather than
            # being treated as a new command.
            next_field = state["missing_params"][0]
            state["direct_response"] = _next_field_question(next_field)
            return state

        # Normal tool-backed intent (owned by this agent), with everything
        # it needed successfully collected and (if applicable) executed.
        parts = [
            agent.system_prompt,
            "\nRESPONSE QUALITY: Write a professional, concise, user-friendly "
            "confirmation grounded only in the data below. For a successful "
            "create/update/record action, confirm what was done using clear "
            "human-readable labels (e.g. 'Roll Number:', 'Department:', "
            "'Semester:') rather than raw database IDs. For a failed action, "
            "explain briefly and professionally what went wrong.",
        ]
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
    """Compile and return a LangGraph StateGraph for the given agent instance.

    Compiled with a per-agent MemorySaver checkpointer so that multi-turn
    slot-filling state (awaiting_tool/collected_params) persists across
    separate `run_pipeline` calls that share the same session_id (used as
    the LangGraph thread_id) — this is what lets a conversation like
    "Enter marks." -> "CSE2201" -> "CS501" -> "Internal 1" -> "82" complete
    across multiple requests without losing context.
    """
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

    return graph.compile(checkpointer=MemorySaver())


def run_pipeline(agent, *, message: str, session_id: str, context: dict, history: list[dict]) -> AgentState:
    """Run the compiled graph through the 'build_prompt' step (everything before LLM generation).

    `session_id` doubles as the LangGraph checkpoint thread_id, so
    `awaiting_tool`/`collected_params` from a prior turn in the same session
    are automatically carried into this invocation.
    """
    initial_state: AgentState = {
        "message": message,
        "session_id": session_id,
        "context": context or {},
        "history": history or [],
        "tools_used": [],
    }
    compiled = agent.workflow
    config = {"configurable": {"thread_id": session_id}}
    final_state = compiled.invoke(initial_state, config=config)
    return final_state