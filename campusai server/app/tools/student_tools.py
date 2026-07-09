"""Tools owned exclusively by the Student Agent (owner='student')."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.university_repo import university_repo
from app.services.calculator_service import calculator_service
from app.tools.permission import Tool, tool_registry


def get_profile_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    return {
        "roll_number": student.roll_number,
        "name": student.name,
        "email": student.email,
        "department_id": student.department_id,
        "semester": student.semester,
        "year_of_admission": student.year_of_admission,
    }


def get_marks_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    marks = university_repo.get_marks_for_student(db, student.id, params.get("subject_id"))
    return {
        "marks": [
            {
                "subject_id": m.subject_id,
                "exam_type": m.exam_type,
                "marks_obtained": float(m.marks_obtained),
                "max_marks": float(m.max_marks),
            }
            for m in marks
        ]
    }


def get_gpa_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    marks = university_repo.get_marks_for_student(db, student.id)
    values = [float(m.marks_obtained) for m in marks]
    max_values = [float(m.max_marks) for m in marks] or [100]
    gpa = calculator_service.gpa_from_marks(values, max_values[0] if max_values else 100)
    return {"gpa": gpa, "num_exams_considered": len(values)}


def get_attendance_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    records = university_repo.get_attendance_for_student(db, student.id, params.get("subject_id"))
    present = sum(1 for r in records if r.status == "present")
    total = len(records)
    pct = calculator_service.attendance_percentage(present, total)
    return {"present": present, "total": total, "attendance_percentage": pct}


def get_fees_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    payments = university_repo.get_fee_payments_for_student(db, student.id)
    fee_structure = university_repo.get_fee_structure(db, student.department_id, student.semester)
    return {
        "fee_structure": {
            "total_fee": float(fee_structure.total_fee) if fee_structure else None,
            "due_date": str(fee_structure.due_date) if fee_structure else None,
        },
        "payments": [
            {"amount_paid": float(p.amount_paid), "status": p.status, "payment_date": str(p.payment_date)}
            for p in payments
        ],
    }


def get_timetable_tool(db: Session, params: dict) -> dict:
    student = _resolve_student(db, params)
    if not student:
        return {"error": "Student not found"}
    entries = university_repo.get_timetable(db, student.department_id, student.semester)
    return {
        "timetable": [
            {
                "day": e.day_of_week,
                "period": e.period_number,
                "start_time": e.start_time,
                "end_time": e.end_time,
                "subject_id": e.subject_id,
                "room": e.room,
            }
            for e in entries
        ]
    }


def get_assignments_tool(db: Session, params: dict) -> dict:
    subject_id = params.get("subject_id")
    assignments = university_repo.list_assignments(db, subject_id)
    return {
        "assignments": [
            {"title": a.title, "description": a.description, "due_date": str(a.due_date)}
            for a in assignments
        ]
    }


def _resolve_student(db: Session, params: dict):
    if params.get("roll_number"):
        return university_repo.get_student_by_roll(db, params["roll_number"])
    if params.get("student_id"):
        return university_repo.get_student_by_id(db, params["student_id"])
    return None


def register_student_tools() -> None:
    tool_registry.register(Tool("get_student_profile", "Get the student's own profile information.", "student", get_profile_tool))
    tool_registry.register(Tool("get_student_marks", "Get the student's exam marks.", "student", get_marks_tool))
    tool_registry.register(Tool("get_student_gpa", "Compute the student's GPA from recorded marks.", "student", get_gpa_tool))
    tool_registry.register(Tool("get_student_attendance", "Get the student's attendance percentage.", "student", get_attendance_tool))
    tool_registry.register(Tool("get_student_fees", "Get the student's fee structure and payment history.", "student", get_fees_tool))
    tool_registry.register(Tool("get_student_timetable", "Get the student's weekly class timetable.", "student", get_timetable_tool))
    tool_registry.register(Tool("get_student_assignments", "Get assignments for the student's subjects.", "student", get_assignments_tool))
