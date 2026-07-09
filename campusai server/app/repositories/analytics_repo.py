"""
Analytics repository.

Read-only aggregate queries used exclusively by the Director Agent for
university-wide KPIs and dashboards. Kept separate from the transactional
repositories to make clear these are cross-cutting, reporting-only queries.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.placement import Interview, PlacementDrive
from app.models.university import Attendance, Department, FeePayment, Mark, Student


class AnalyticsRepository:
    def total_students(self, db: Session) -> int:
        return db.execute(select(func.count(Student.id))).scalar_one()

    def students_per_department(self, db: Session) -> list[dict]:
        stmt = (
            select(Department.name, func.count(Student.id))
            .join(Student, Student.department_id == Department.id)
            .group_by(Department.name)
        )
        return [{"department": name, "students": count} for name, count in db.execute(stmt).all()]

    def average_marks_per_department(self, db: Session) -> list[dict]:
        stmt = (
            select(Department.name, func.avg(Mark.marks_obtained))
            .join(Student, Student.department_id == Department.id)
            .join(Mark, Mark.student_id == Student.id)
            .group_by(Department.name)
        )
        return [
            {"department": name, "average_marks": round(float(avg), 2) if avg else 0.0}
            for name, avg in db.execute(stmt).all()
        ]

    def overall_attendance_percentage(self, db: Session) -> float:
        total = db.execute(select(func.count(Attendance.id))).scalar_one()
        present = db.execute(
            select(func.count(Attendance.id)).where(Attendance.status == "present")
        ).scalar_one()
        if total == 0:
            return 0.0
        return round((present / total) * 100, 2)

    def total_fee_collected(self, db: Session) -> float:
        result = db.execute(select(func.sum(FeePayment.amount_paid))).scalar_one()
        return float(result) if result else 0.0

    def placement_summary(self, db: Session) -> dict:
        total_drives = db.execute(select(func.count(PlacementDrive.id))).scalar_one()
        total_selected = db.execute(
            select(func.count(Interview.id)).where(Interview.result == "selected")
        ).scalar_one()
        return {"total_drives": total_drives, "students_selected": total_selected}


analytics_repo = AnalyticsRepository()
