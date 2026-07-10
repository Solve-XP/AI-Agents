"""Tools owned exclusively by the Admin Agent (owner='admin')."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.repositories.university_repo import university_repo
from app.tools.permission import Tool, tool_registry


def create_department_tool(db: Session, params: dict) -> dict:
    dept = university_repo.create_department(db, code=params["code"], name=params["name"])
    return {"status": "created", "department_id": dept.id}


def create_student_tool(db: Session, params: dict) -> dict:
    student = university_repo.create_student(
        db,
        roll_number=params["roll_number"],
        name=params["name"],
        email=params["email"],
        department_id=params["department_id"],
        semester=params.get("semester", 1),
        year_of_admission=params.get("year_of_admission", dt.date.today().year),
        phone=params.get("phone"),
        guardian_name=params.get("guardian_name"),
    )
    department = university_repo.get_department_by_id(db, student.department_id)
    return {
        "status": "created",
        "student_id": student.id,
        "roll_number": student.roll_number,
        "name": student.name,
        "email": student.email,
        "department": department.name if department else None,
        "department_code": department.code if department else None,
        "semester": student.semester,
        "year_of_admission": student.year_of_admission,
    }


def create_faculty_tool(db: Session, params: dict) -> dict:
    faculty = university_repo.create_faculty(
        db,
        employee_code=params["employee_code"],
        name=params["name"],
        email=params["email"],
        department_id=params["department_id"],
        designation=params.get("designation", "Assistant Professor"),
        is_hod=params.get("is_hod", False),
        specialization=params.get("specialization"),
    )
    department = university_repo.get_department_by_id(db, faculty.department_id)
    return {
        "status": "created",
        "faculty_id": faculty.id,
        "employee_code": faculty.employee_code,
        "name": faculty.name,
        "email": faculty.email,
        "department": department.name if department else None,
        "department_code": department.code if department else None,
        "designation": faculty.designation,
    }


def bulk_import_students_tool(db: Session, params: dict) -> dict:
    created = university_repo.bulk_create_students(db, params["rows"])
    return {"status": "imported", "count": len(created)}


def bulk_import_faculty_tool(db: Session, params: dict) -> dict:
    created = university_repo.bulk_create_faculty(db, params["rows"])
    return {"status": "imported", "count": len(created)}


def create_fee_structure_tool(db: Session, params: dict) -> dict:
    fee = university_repo.create_fee_structure(
        db,
        department_id=params["department_id"],
        semester=params["semester"],
        academic_year=params["academic_year"],
        tuition_fee=params["tuition_fee"],
        exam_fee=params["exam_fee"],
        hostel_fee=params.get("hostel_fee", 0),
        library_fee=params.get("library_fee", 0),
        total_fee=params["total_fee"],
        due_date=dt.date.fromisoformat(params["due_date"]),
    )
    return {"status": "created", "fee_structure_id": fee.id}


def post_university_notice_tool(db: Session, params: dict) -> dict:
    notice = university_repo.create_notice(
        db,
        title=params["title"],
        body=params["body"],
        scope="university",
        department_id=None,
        posted_by_role="admin",
    )
    return {"status": "posted", "notice_id": notice.id}


def create_calendar_event_tool(db: Session, params: dict) -> dict:
    event = university_repo.create_calendar_event(
        db,
        title=params["title"],
        event_type=params["event_type"],
        start_date=dt.date.fromisoformat(params["start_date"]),
        end_date=dt.date.fromisoformat(params["end_date"]),
        description=params.get("description"),
    )
    return {"status": "created", "event_id": event.id}


def list_departments_tool(db: Session, params: dict) -> dict:
    depts = university_repo.list_departments(db)
    return {"departments": [{"id": d.id, "code": d.code, "name": d.name} for d in depts]}


def register_admin_tools() -> None:
    tool_registry.register(Tool("create_department", "Create a new university department.", "admin", create_department_tool))
    tool_registry.register(Tool("create_student", "Create a new student record.", "admin", create_student_tool))
    tool_registry.register(Tool("create_faculty", "Create a new faculty record.", "admin", create_faculty_tool))
    tool_registry.register(Tool("bulk_import_students", "Bulk import multiple student records.", "admin", bulk_import_students_tool))
    tool_registry.register(Tool("bulk_import_faculty", "Bulk import multiple faculty records.", "admin", bulk_import_faculty_tool))
    tool_registry.register(Tool("create_fee_structure", "Define a fee structure for a department/semester.", "admin", create_fee_structure_tool))
    tool_registry.register(Tool("post_university_notice", "Post a university-wide notice.", "admin", post_university_notice_tool))
    tool_registry.register(Tool("create_calendar_event", "Add an event to the academic calendar.", "admin", create_calendar_event_tool))
    tool_registry.register(Tool("list_departments", "List all university departments.", "admin", list_departments_tool))