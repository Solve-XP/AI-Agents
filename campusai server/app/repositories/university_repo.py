"""
University repository.

Contains ALL SQLAlchemy queries against core university tables
(students, faculty, departments, subjects, marks, attendance, fees,
notices, calendar, timetable, assignments, study materials). No
business logic here — only data access. Business logic belongs in
app.services.* consumers (the tool layer calls this repo directly
since the logic is simple CRUD for this POC).

Identifier lookups (roll number, employee code, department code, subject
code) are case-insensitive so natural-language input like "cse2201" or
"cse" resolves the same as "CSE2201" / "CSE".
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.university import (
    AcademicCalendarEvent,
    Assignment,
    Attendance,
    Department,
    Faculty,
    FeePayment,
    FeeStructure,
    Mark,
    Notice,
    Student,
    StudyMaterial,
    Subject,
    Timetable,
)


class UniversityRepository:
    # ---------------------------------------------------------------- Students
    def get_student_by_roll(self, db: Session, roll_number: str) -> Student | None:
        return db.execute(
            select(Student).where(Student.roll_number.ilike(roll_number))
        ).scalar_one_or_none()

    def get_student_by_id(self, db: Session, student_id: int) -> Student | None:
        return db.get(Student, student_id)

    def list_students(self, db: Session, department_id: int | None = None) -> list[Student]:
        stmt = select(Student)
        if department_id:
            stmt = stmt.where(Student.department_id == department_id)
        return list(db.execute(stmt).scalars().all())

    def create_student(self, db: Session, **kwargs) -> Student:
        student = Student(**kwargs)
        db.add(student)
        db.flush()
        return student

    def update_student(self, db: Session, student_id: int, **kwargs) -> Student | None:
        student = self.get_student_by_id(db, student_id)
        if not student:
            return None
        for key, value in kwargs.items():
            setattr(student, key, value)
        db.add(student)
        db.flush()
        return student

    def bulk_create_students(self, db: Session, rows: list[dict]) -> list[Student]:
        students = [Student(**row) for row in rows]
        db.add_all(students)
        db.flush()
        return students

    # ---------------------------------------------------------------- Faculty
    def get_faculty_by_code(self, db: Session, employee_code: str) -> Faculty | None:
        return db.execute(
            select(Faculty).where(Faculty.employee_code.ilike(employee_code))
        ).scalar_one_or_none()

    def get_faculty_by_id(self, db: Session, faculty_id: int) -> Faculty | None:
        return db.get(Faculty, faculty_id)

    def list_faculty(self, db: Session, department_id: int | None = None) -> list[Faculty]:
        stmt = select(Faculty)
        if department_id:
            stmt = stmt.where(Faculty.department_id == department_id)
        return list(db.execute(stmt).scalars().all())

    def create_faculty(self, db: Session, **kwargs) -> Faculty:
        faculty = Faculty(**kwargs)
        db.add(faculty)
        db.flush()
        return faculty

    def bulk_create_faculty(self, db: Session, rows: list[dict]) -> list[Faculty]:
        faculty_list = [Faculty(**row) for row in rows]
        db.add_all(faculty_list)
        db.flush()
        return faculty_list

    # ------------------------------------------------------------ Departments
    def get_department_by_code(self, db: Session, code: str) -> Department | None:
        return db.execute(
            select(Department).where(Department.code.ilike(code))
        ).scalar_one_or_none()

    def get_department_by_id(self, db: Session, department_id: int) -> Department | None:
        return db.get(Department, department_id)

    def list_departments(self, db: Session) -> list[Department]:
        return list(db.execute(select(Department)).scalars().all())

    def create_department(self, db: Session, **kwargs) -> Department:
        department = Department(**kwargs)
        db.add(department)
        db.flush()
        return department

    # ---------------------------------------------------------------- Subjects
    def get_subject_by_code(self, db: Session, code: str) -> Subject | None:
        return db.execute(select(Subject).where(Subject.code.ilike(code))).scalar_one_or_none()

    def get_subject_by_id(self, db: Session, subject_id: int) -> Subject | None:
        return db.get(Subject, subject_id)

    def list_subjects(
        self, db: Session, department_id: int | None = None, semester: int | None = None
    ) -> list[Subject]:
        stmt = select(Subject)
        if department_id:
            stmt = stmt.where(Subject.department_id == department_id)
        if semester:
            stmt = stmt.where(Subject.semester == semester)
        return list(db.execute(stmt).scalars().all())

    def create_subject(self, db: Session, **kwargs) -> Subject:
        subject = Subject(**kwargs)
        db.add(subject)
        db.flush()
        return subject

    # ------------------------------------------------------------------ Marks
    def get_marks_for_student(
        self, db: Session, student_id: int, subject_id: int | None = None
    ) -> list[Mark]:
        stmt = select(Mark).where(Mark.student_id == student_id)
        if subject_id:
            stmt = stmt.where(Mark.subject_id == subject_id)
        return list(db.execute(stmt).scalars().all())

    def add_mark(self, db: Session, **kwargs) -> Mark:
        mark = Mark(**kwargs)
        db.add(mark)
        db.flush()
        return mark

    # ------------------------------------------------------------ Attendance
    def get_attendance_for_student(
        self, db: Session, student_id: int, subject_id: int | None = None
    ) -> list[Attendance]:
        stmt = select(Attendance).where(Attendance.student_id == student_id)
        if subject_id:
            stmt = stmt.where(Attendance.subject_id == subject_id)
        return list(db.execute(stmt).scalars().all())

    def mark_attendance(self, db: Session, **kwargs) -> Attendance:
        record = Attendance(**kwargs)
        db.add(record)
        db.flush()
        return record

    def bulk_mark_attendance(self, db: Session, rows: list[dict]) -> list[Attendance]:
        records = [Attendance(**row) for row in rows]
        db.add_all(records)
        db.flush()
        return records

    # ---------------------------------------------------------------- Fees
    def get_fee_structure(
        self, db: Session, department_id: int, semester: int
    ) -> FeeStructure | None:
        return db.execute(
            select(FeeStructure).where(
                FeeStructure.department_id == department_id,
                FeeStructure.semester == semester,
            )
        ).scalar_one_or_none()

    def create_fee_structure(self, db: Session, **kwargs) -> FeeStructure:
        fee = FeeStructure(**kwargs)
        db.add(fee)
        db.flush()
        return fee

    def get_fee_payments_for_student(self, db: Session, student_id: int) -> list[FeePayment]:
        return list(
            db.execute(
                select(FeePayment).where(FeePayment.student_id == student_id)
            ).scalars().all()
        )

    def record_fee_payment(self, db: Session, **kwargs) -> FeePayment:
        payment = FeePayment(**kwargs)
        db.add(payment)
        db.flush()
        return payment

    # -------------------------------------------------------------- Notices
    def list_notices(
        self, db: Session, scope: str | None = None, department_id: int | None = None
    ) -> list[Notice]:
        stmt = select(Notice).order_by(Notice.published_at.desc())
        if scope:
            stmt = stmt.where(Notice.scope == scope)
        if department_id:
            stmt = stmt.where(Notice.department_id == department_id)
        return list(db.execute(stmt).scalars().all())

    def create_notice(self, db: Session, **kwargs) -> Notice:
        notice = Notice(**kwargs)
        db.add(notice)
        db.flush()
        return notice

    # ---------------------------------------------------------- Calendar
    def list_calendar_events(
        self, db: Session, start: dt.date | None = None, end: dt.date | None = None
    ) -> list[AcademicCalendarEvent]:
        stmt = select(AcademicCalendarEvent).order_by(AcademicCalendarEvent.start_date)
        if start:
            stmt = stmt.where(AcademicCalendarEvent.start_date >= start)
        if end:
            stmt = stmt.where(AcademicCalendarEvent.end_date <= end)
        return list(db.execute(stmt).scalars().all())

    def create_calendar_event(self, db: Session, **kwargs) -> AcademicCalendarEvent:
        event = AcademicCalendarEvent(**kwargs)
        db.add(event)
        db.flush()
        return event

    # --------------------------------------------------------- Timetable
    def get_timetable(
        self, db: Session, department_id: int, semester: int
    ) -> list[Timetable]:
        stmt = select(Timetable).where(
            Timetable.department_id == department_id, Timetable.semester == semester
        ).order_by(Timetable.day_of_week, Timetable.period_number)
        return list(db.execute(stmt).scalars().all())

    def create_timetable_entry(self, db: Session, **kwargs) -> Timetable:
        entry = Timetable(**kwargs)
        db.add(entry)
        db.flush()
        return entry

    # ------------------------------------------------------- Assignments
    def list_assignments(self, db: Session, subject_id: int | None = None) -> list[Assignment]:
        stmt = select(Assignment)
        if subject_id:
            stmt = stmt.where(Assignment.subject_id == subject_id)
        return list(db.execute(stmt).scalars().all())

    def create_assignment(self, db: Session, **kwargs) -> Assignment:
        assignment = Assignment(**kwargs)
        db.add(assignment)
        db.flush()
        return assignment

    # --------------------------------------------------- Study materials
    def list_study_materials(self, db: Session, subject_id: int | None = None) -> list[StudyMaterial]:
        stmt = select(StudyMaterial)
        if subject_id:
            stmt = stmt.where(StudyMaterial.subject_id == subject_id)
        return list(db.execute(stmt).scalars().all())

    def add_study_material(self, db: Session, **kwargs) -> StudyMaterial:
        material = StudyMaterial(**kwargs)
        db.add(material)
        db.flush()
        return material


university_repo = UniversityRepository()