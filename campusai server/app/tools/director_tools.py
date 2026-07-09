"""Tools owned exclusively by the Director Agent (owner='director').

All tools here are read-only analytics/reporting over data owned by
other agents — the Director never mutates data, only consumes it.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.analytics_repo import analytics_repo
from app.tools.permission import Tool, tool_registry


def university_kpi_dashboard_tool(db: Session, params: dict) -> dict:
    return {
        "total_students": analytics_repo.total_students(db),
        "overall_attendance_percentage": analytics_repo.overall_attendance_percentage(db),
        "total_fee_collected": analytics_repo.total_fee_collected(db),
        "placement_summary": analytics_repo.placement_summary(db),
    }


def students_per_department_tool(db: Session, params: dict) -> dict:
    return {"breakdown": analytics_repo.students_per_department(db)}


def academic_performance_report_tool(db: Session, params: dict) -> dict:
    return {"average_marks_by_department": analytics_repo.average_marks_per_department(db)}


def placement_performance_report_tool(db: Session, params: dict) -> dict:
    return {"summary": analytics_repo.placement_summary(db)}


def fee_collection_report_tool(db: Session, params: dict) -> dict:
    return {"total_fee_collected": analytics_repo.total_fee_collected(db)}


def register_director_tools() -> None:
    tool_registry.register(Tool("university_kpi_dashboard", "Get a high-level university-wide KPI dashboard.", "director", university_kpi_dashboard_tool))
    tool_registry.register(Tool("students_per_department", "Get a breakdown of student counts per department.", "director", students_per_department_tool))
    tool_registry.register(Tool("academic_performance_report", "Get average academic performance per department.", "director", academic_performance_report_tool))
    tool_registry.register(Tool("placement_performance_report", "Get a university-wide placement performance summary.", "director", placement_performance_report_tool))
    tool_registry.register(Tool("fee_collection_report", "Get a university-wide fee collection report.", "director", fee_collection_report_tool))
