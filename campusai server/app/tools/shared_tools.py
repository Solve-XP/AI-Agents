"""
Shared tools available to every agent: RAG search over ingested documents,
university notices, academic calendar lookup, and a safe calculator.

Each tool function has the signature (db: Session, params: dict) -> dict
and is registered with owner="shared" so every agent may call it.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.repositories.university_repo import university_repo
from app.services.calculator_service import calculator_service
from app.services.rag_service import rag_service
from app.tools.permission import Tool, tool_registry


def rag_search_tool(db: Session, params: dict) -> dict:
    """Search ingested documents relevant to the calling agent's scope."""
    query = params["query"]
    agent_scope = params["agent_scope"]
    top_k = params.get("top_k", 5)
    results = rag_service.search(db, query=query, agent_scope=agent_scope, top_k=top_k)
    return {
        "query": query,
        "results": results,
        "context": rag_service.format_context(results),
    }


def notices_tool(db: Session, params: dict) -> dict:
    """Fetch university / department / placement notices."""
    scope = params.get("scope")
    department_id = params.get("department_id")
    notices = university_repo.list_notices(db, scope=scope, department_id=department_id)
    return {
        "notices": [
            {"title": n.title, "body": n.body, "scope": n.scope, "published_at": str(n.published_at)}
            for n in notices
        ]
    }


def academic_calendar_tool(db: Session, params: dict) -> dict:
    """Fetch academic calendar events, optionally filtered by date range."""
    start = params.get("start_date")
    end = params.get("end_date")
    start_date = dt.date.fromisoformat(start) if start else None
    end_date = dt.date.fromisoformat(end) if end else None
    events = university_repo.list_calendar_events(db, start=start_date, end=end_date)
    return {
        "events": [
            {
                "title": e.title,
                "type": e.event_type,
                "start_date": str(e.start_date),
                "end_date": str(e.end_date),
                "description": e.description,
            }
            for e in events
        ]
    }


def calculator_tool(db: Session, params: dict) -> dict:
    """Evaluate an arithmetic expression (natural language or symbolic) or compute GPA/percentage/attendance."""
    mode = params.get("mode", "expression")
    if mode == "natural_language":
        value = calculator_service.parse_natural_language(params["expression"])
        return {"result": value}
    if mode == "expression":
        value = calculator_service.safe_eval(params["expression"])
        return {"result": value}
    if mode == "percentage":
        return {"result": calculator_service.percentage(params["obtained"], params["maximum"])}
    if mode == "gpa":
        return {"result": calculator_service.gpa_from_marks(params["marks_list"], params.get("max_marks", 100))}
    if mode == "attendance":
        return {"result": calculator_service.attendance_percentage(params["present"], params["total"])}
    raise ValueError(f"Unknown calculator mode: {mode}")


def register_shared_tools() -> None:
    tool_registry.register(
        Tool(
            name="rag_search",
            description="Semantic search over ingested university documents scoped to the calling agent.",
            owner="shared",
            func=rag_search_tool,
        )
    )
    tool_registry.register(
        Tool(
            name="get_notices",
            description="Retrieve university, department, or placement notices.",
            owner="shared",
            func=notices_tool,
        )
    )
    tool_registry.register(
        Tool(
            name="get_academic_calendar",
            description="Retrieve academic calendar events (exams, holidays, deadlines).",
            owner="shared",
            func=academic_calendar_tool,
        )
    )
    tool_registry.register(
        Tool(
            name="calculator",
            description="Perform arithmetic (including natural language), percentage, GPA, or attendance calculations.",
            owner="shared",
            func=calculator_tool,
        )
    )