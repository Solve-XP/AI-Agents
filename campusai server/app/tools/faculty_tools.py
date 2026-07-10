"""Tools owned exclusively by the Faculty Agent (owner='faculty')."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.repositories.university_repo import university_repo
from app.tools.permission import Tool, tool_registry


def enter_marks_tool(db: Session, params: dict) -> dict:
    mark = university_repo.add_mark(
        db,
        student_id=params["student_id"],
        subject_id=params["subject_id"],
        exam_type=params["exam_type"],
        marks_obtained=params["marks_obtained"],
        max_marks=params.get("max_marks", 100),
        entered_by_faculty_id=params["faculty_id"],
    )
    student = university_repo.get_student_by_id(db, params["student_id"])
    subject = university_repo.get_subject_by_id(db, params["subject_id"])
    return {
        "status": "recorded",
        "mark_id": mark.id,
        "student_roll_number": student.roll_number if student else None,
        "student_name": student.name if student else None,
        "subject": subject.name if subject else None,
        "subject_code": subject.code if subject else None,
        "exam_type": mark.exam_type,
        "marks_obtained": float(mark.marks_obtained),
        "max_marks": float(mark.max_marks),
    }


def mark_attendance_tool(db: Session, params: dict) -> dict:
    record = university_repo.mark_attendance(
        db,
        student_id=params["student_id"],
        subject_id=params["subject_id"],
        date=dt.date.fromisoformat(params.get("date", dt.date.today().isoformat())),
        status=params["status"],
        marked_by_faculty_id=params["faculty_id"],
    )
    student = university_repo.get_student_by_id(db, params["student_id"])
    subject = university_repo.get_subject_by_id(db, params["subject_id"])
    return {
        "status": "recorded",
        "attendance_id": record.id,
        "student_roll_number": student.roll_number if student else None,
        "student_name": student.name if student else None,
        "subject": subject.name if subject else None,
        "date": str(record.date),
        "attendance_status": record.status,
    }


def bulk_mark_attendance_tool(db: Session, params: dict) -> dict:
    rows = params["records"]
    for row in rows:
        row.setdefault("date", dt.date.today())
        row["marked_by_faculty_id"] = params["faculty_id"]
        row["subject_id"] = params["subject_id"]
    created = university_repo.bulk_mark_attendance(db, rows)
    return {"status": "recorded", "count": len(created)}


def create_assignment_tool(db: Session, params: dict) -> dict:
    assignment = university_repo.create_assignment(
        db,
        subject_id=params["subject_id"],
        title=params["title"],
        description=params["description"],
        due_date=dt.date.fromisoformat(params["due_date"]),
        created_by_faculty_id=params["faculty_id"],
    )
    subject = university_repo.get_subject_by_id(db, params["subject_id"])
    return {
        "status": "created",
        "assignment_id": assignment.id,
        "title": assignment.title,
        "subject": subject.name if subject else None,
        "subject_code": subject.code if subject else None,
        "due_date": str(assignment.due_date),
    }


def upload_study_material_tool(db: Session, params: dict) -> dict:
    material = university_repo.add_study_material(
        db,
        subject_id=params["subject_id"],
        title=params["title"],
        file_path=params["file_path"],
        uploaded_by_faculty_id=params["faculty_id"],
    )
    return {"status": "uploaded", "material_id": material.id}


def get_subject_roster_tool(db: Session, params: dict) -> dict:
    subject = university_repo.get_subject_by_code(db, params["subject_code"]) if params.get("subject_code") else None
    subject_id = subject.id if subject else params.get("subject_id")
    students = university_repo.list_students(db, params.get("department_id"))
    return {
        "subject_id": subject_id,
        "students": [{"id": s.id, "roll_number": s.roll_number, "name": s.name} for s in students],
    }


def create_lesson_plan_tool(db: Session, params: dict) -> dict:
    # Lesson plans are stored as study materials with a special title prefix for this POC.
    material = university_repo.add_study_material(
        db,
        subject_id=params["subject_id"],
        title=f"Lesson Plan: {params['title']}",
        file_path=params.get("file_path", "in-memory://lesson-plan"),
        uploaded_by_faculty_id=params["faculty_id"],
    )
    return {"status": "created", "lesson_plan_id": material.id}


def register_faculty_tools() -> None:
    tool_registry.register(Tool("enter_marks", "Enter or update exam marks for a student.", "faculty", enter_marks_tool))
    tool_registry.register(Tool("mark_attendance", "Mark attendance for a single student.", "faculty", mark_attendance_tool))
    tool_registry.register(Tool("bulk_mark_attendance", "Mark attendance for multiple students at once.", "faculty", bulk_mark_attendance_tool))
    tool_registry.register(Tool("create_assignment", "Create a new assignment for a subject.", "faculty", create_assignment_tool))
    tool_registry.register(Tool("upload_study_material", "Upload/register study material for a subject.", "faculty", upload_study_material_tool))
    tool_registry.register(Tool("get_subject_roster", "Get the list of students enrolled for a subject/department.", "faculty", get_subject_roster_tool))
    tool_registry.register(Tool("create_lesson_plan", "Create a lesson plan entry for a subject.", "faculty", create_lesson_plan_tool))