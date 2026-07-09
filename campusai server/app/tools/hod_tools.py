"""Tools owned exclusively by the HOD Agent (owner='hod')."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.university_repo import university_repo
from app.tools.permission import Tool, tool_registry


def create_timetable_entry_tool(db: Session, params: dict) -> dict:
    entry = university_repo.create_timetable_entry(
        db,
        department_id=params["department_id"],
        semester=params["semester"],
        day_of_week=params["day_of_week"],
        period_number=params["period_number"],
        start_time=params["start_time"],
        end_time=params["end_time"],
        subject_id=params["subject_id"],
        faculty_id=params["faculty_id"],
        room=params["room"],
    )
    return {"status": "created", "timetable_id": entry.id}


def get_department_timetable_tool(db: Session, params: dict) -> dict:
    entries = university_repo.get_timetable(db, params["department_id"], params["semester"])
    return {
        "timetable": [
            {"day": e.day_of_week, "period": e.period_number, "subject_id": e.subject_id, "faculty_id": e.faculty_id, "room": e.room}
            for e in entries
        ]
    }


def manage_curriculum_tool(db: Session, params: dict) -> dict:
    subject = university_repo.create_subject(
        db,
        code=params["code"],
        name=params["name"],
        department_id=params["department_id"],
        semester=params["semester"],
        credits=params.get("credits", 4),
        faculty_id=params.get("faculty_id"),
    )
    return {"status": "created", "subject_id": subject.id}


def faculty_workload_report_tool(db: Session, params: dict) -> dict:
    faculty_list = university_repo.list_faculty(db, params.get("department_id"))
    report = []
    for f in faculty_list:
        subjects = [s for s in university_repo.list_subjects(db, params.get("department_id")) if s.faculty_id == f.id]
        report.append({"faculty_id": f.id, "name": f.name, "subjects_assigned": len(subjects)})
    return {"workload_report": report}


def post_department_notice_tool(db: Session, params: dict) -> dict:
    notice = university_repo.create_notice(
        db,
        title=params["title"],
        body=params["body"],
        scope="department",
        department_id=params["department_id"],
        posted_by_role="hod",
    )
    return {"status": "posted", "notice_id": notice.id}


def department_report_tool(db: Session, params: dict) -> dict:
    department_id = params["department_id"]
    students = university_repo.list_students(db, department_id)
    faculty_list = university_repo.list_faculty(db, department_id)
    subjects = university_repo.list_subjects(db, department_id)
    return {
        "department_id": department_id,
        "total_students": len(students),
        "total_faculty": len(faculty_list),
        "total_subjects": len(subjects),
    }


def register_hod_tools() -> None:
    tool_registry.register(Tool("create_timetable_entry", "Create a timetable slot for the department.", "hod", create_timetable_entry_tool))
    tool_registry.register(Tool("get_department_timetable", "Get the full timetable for a department/semester.", "hod", get_department_timetable_tool))
    tool_registry.register(Tool("manage_curriculum", "Add/update a subject in the department curriculum.", "hod", manage_curriculum_tool))
    tool_registry.register(Tool("faculty_workload_report", "Generate a faculty workload report for the department.", "hod", faculty_workload_report_tool))
    tool_registry.register(Tool("post_department_notice", "Post a department-scoped notice.", "hod", post_department_notice_tool))
    tool_registry.register(Tool("department_report", "Generate a summary report for the department.", "hod", department_report_tool))
