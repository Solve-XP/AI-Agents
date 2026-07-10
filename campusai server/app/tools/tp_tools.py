"""Tools owned exclusively by the Training & Placement Agent (owner='tp')."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.repositories.placement_repo import placement_repo
from app.repositories.university_repo import university_repo
from app.tools.permission import Tool, tool_registry


def list_companies_tool(db: Session, params: dict) -> dict:
    companies = placement_repo.list_companies(db)
    return {"companies": [{"id": c.id, "name": c.name, "industry": c.industry} for c in companies]}


def create_drive_tool(db: Session, params: dict) -> dict:
    drive = placement_repo.create_drive(
        db,
        company_id=params["company_id"],
        role_title=params["role_title"],
        package_lpa=params["package_lpa"],
        drive_date=dt.date.fromisoformat(params["drive_date"]),
        registration_deadline=dt.date.fromisoformat(params["registration_deadline"]),
        status=params.get("status", "upcoming"),
        description=params.get("description"),
    )
    company = placement_repo.get_company_by_id(db, params["company_id"])
    return {
        "status": "created",
        "drive_id": drive.id,
        "company": company.name if company else None,
        "role_title": drive.role_title,
        "package_lpa": float(drive.package_lpa),
        "drive_date": str(drive.drive_date),
        "registration_deadline": str(drive.registration_deadline),
    }


def list_drives_tool(db: Session, params: dict) -> dict:
    drives = placement_repo.list_drives(db, params.get("status"))
    return {
        "drives": [
            {
                "id": d.id,
                "company_id": d.company_id,
                "role_title": d.role_title,
                "package_lpa": float(d.package_lpa),
                "drive_date": str(d.drive_date),
                "status": d.status,
            }
            for d in drives
        ]
    }


def check_eligibility_tool(db: Session, params: dict) -> dict:
    drive_id = params["drive_id"]
    student_id = params["student_id"]
    rule = placement_repo.get_eligibility_for_drive(db, drive_id)
    student = university_repo.get_student_by_id(db, student_id)
    if not rule or not student:
        return {"eligible": False, "reason": "Drive or student not found"}
    department = university_repo.get_department_by_id(db, student.department_id)
    dept_codes = [c.strip() for c in rule.eligible_departments.split(",")]
    eligible = department.code in dept_codes and student.semester >= rule.min_semester
    return {"eligible": eligible, "min_cgpa": float(rule.min_cgpa), "min_semester": rule.min_semester}


def schedule_interview_tool(db: Session, params: dict) -> dict:
    interview = placement_repo.schedule_interview(
        db,
        drive_id=params["drive_id"],
        student_id=params["student_id"],
        round_name=params["round_name"],
        scheduled_at=dt.datetime.fromisoformat(params["scheduled_at"]),
    )
    student = university_repo.get_student_by_id(db, params["student_id"])
    drive = placement_repo.get_drive(db, params["drive_id"])
    company = placement_repo.get_company_by_id(db, drive.company_id) if drive else None
    return {
        "status": "scheduled",
        "interview_id": interview.id,
        "student_roll_number": student.roll_number if student else None,
        "student_name": student.name if student else None,
        "company": company.name if company else None,
        "round_name": interview.round_name,
        "scheduled_at": str(interview.scheduled_at),
    }


def update_interview_result_tool(db: Session, params: dict) -> dict:
    interview = placement_repo.update_interview_result(db, params["interview_id"], params["result"])
    if not interview:
        return {"error": "Interview not found"}
    return {"status": "updated", "interview_id": interview.id, "result": interview.result}


def get_placement_documents_tool(db: Session, params: dict) -> dict:
    docs = placement_repo.list_documents(db, params.get("document_type"))
    return {"documents": [{"id": d.id, "title": d.title, "type": d.document_type} for d in docs]}


def register_tp_tools() -> None:
    tool_registry.register(Tool("list_companies", "List companies registered for placements.", "tp", list_companies_tool))
    tool_registry.register(Tool("create_placement_drive", "Create a new placement drive for a company.", "tp", create_drive_tool))
    tool_registry.register(Tool("list_placement_drives", "List placement drives, optionally filtered by status.", "tp", list_drives_tool))
    tool_registry.register(Tool("check_eligibility", "Check a student's eligibility for a placement drive.", "tp", check_eligibility_tool))
    tool_registry.register(Tool("schedule_interview", "Schedule an interview round for a student.", "tp", schedule_interview_tool))
    tool_registry.register(Tool("update_interview_result", "Update the result of a scheduled interview.", "tp", update_interview_result_tool))
    tool_registry.register(Tool("get_placement_documents", "Retrieve placement documents (offer letters, brochures, notices).", "tp", get_placement_documents_tool))
    