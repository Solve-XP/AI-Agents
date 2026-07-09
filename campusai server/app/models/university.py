"""
Core university domain models: departments, students, faculty, subjects,
notices, academic calendar, timetable, fees, attendance, marks, assignments.

Ownership (per data ownership rules):
    - Admin owns: Department, Student (creation), Faculty (creation), Subject,
      FeeStructure, FeePayment, Notice (university-wide), AcademicCalendarEvent
    - Faculty owns: Mark, Attendance, Assignment, StudyMaterial
    - HOD owns: Timetable, department-level Notice, curriculum (Subject links)
"""
import datetime as dt

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    hod_faculty_id: Mapped[int | None] = mapped_column(
        ForeignKey("faculty.id"), nullable=True
    )
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    students: Mapped[list["Student"]] = relationship(
        back_populates="department", foreign_keys="Student.department_id"
    )
    faculty_members: Mapped[list["Faculty"]] = relationship(
        back_populates="department", foreign_keys="Faculty.department_id"
    )
    subjects: Mapped[list["Subject"]] = relationship(back_populates="department")


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    roll_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    semester: Mapped[int] = mapped_column(Integer, default=1)
    year_of_admission: Mapped[int] = mapped_column(Integer)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    guardian_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    department: Mapped["Department"] = relationship(
        back_populates="students", foreign_keys=[department_id]
    )
    attendance_records: Mapped[list["Attendance"]] = relationship(back_populates="student")
    marks: Mapped[list["Mark"]] = relationship(back_populates="student")
    fee_payments: Mapped[list["FeePayment"]] = relationship(back_populates="student")


class Faculty(Base):
    __tablename__ = "faculty"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    designation: Mapped[str] = mapped_column(String(100), default="Assistant Professor")
    is_hod: Mapped[bool] = mapped_column(Boolean, default=False)
    specialization: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    department: Mapped["Department"] = relationship(
        back_populates="faculty_members", foreign_keys=[department_id]
    )


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    semester: Mapped[int] = mapped_column(Integer)
    credits: Mapped[int] = mapped_column(Integer, default=4)
    faculty_id: Mapped[int | None] = mapped_column(ForeignKey("faculty.id"), nullable=True)

    department: Mapped["Department"] = relationship(back_populates="subjects")
    assignments: Mapped[list["Assignment"]] = relationship(back_populates="subject")
    study_materials: Mapped[list["StudyMaterial"]] = relationship(back_populates="subject")


class Notice(Base):
    __tablename__ = "notices"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(250))
    body: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(String(30), default="university")  # university|department|placement
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    posted_by_role: Mapped[str] = mapped_column(String(30))  # admin|hod|tp
    published_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class AcademicCalendarEvent(Base):
    __tablename__ = "academic_calendar"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(250))
    event_type: Mapped[str] = mapped_column(String(50))  # exam|holiday|event|deadline
    start_date: Mapped[dt.date] = mapped_column(Date)
    end_date: Mapped[dt.date] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Timetable(Base):
    __tablename__ = "timetables"

    id: Mapped[int] = mapped_column(primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    semester: Mapped[int] = mapped_column(Integer)
    day_of_week: Mapped[str] = mapped_column(String(15))
    period_number: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[str] = mapped_column(String(10))
    end_time: Mapped[str] = mapped_column(String(10))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"))
    room: Mapped[str] = mapped_column(String(30))


class FeeStructure(Base):
    __tablename__ = "fee_structures"

    id: Mapped[int] = mapped_column(primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    semester: Mapped[int] = mapped_column(Integer)
    academic_year: Mapped[str] = mapped_column(String(20))
    tuition_fee: Mapped[float] = mapped_column(Numeric(10, 2))
    exam_fee: Mapped[float] = mapped_column(Numeric(10, 2))
    hostel_fee: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    library_fee: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    total_fee: Mapped[float] = mapped_column(Numeric(10, 2))
    due_date: Mapped[dt.date] = mapped_column(Date)


class FeePayment(Base):
    __tablename__ = "fee_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    fee_structure_id: Mapped[int] = mapped_column(ForeignKey("fee_structures.id"))
    amount_paid: Mapped[float] = mapped_column(Numeric(10, 2))
    payment_date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    status: Mapped[str] = mapped_column(String(20), default="paid")  # paid|partial|pending
    transaction_ref: Mapped[str | None] = mapped_column(String(80), nullable=True)

    student: Mapped["Student"] = relationship(back_populates="fee_payments")


class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    date: Mapped[dt.date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10))  # present|absent
    marked_by_faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"))

    student: Mapped["Student"] = relationship(back_populates="attendance_records")


class Mark(Base):
    __tablename__ = "marks"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    exam_type: Mapped[str] = mapped_column(String(30))  # internal1|internal2|midterm|final
    marks_obtained: Mapped[float] = mapped_column(Numeric(5, 2))
    max_marks: Mapped[float] = mapped_column(Numeric(5, 2), default=100)
    entered_by_faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"))
    entered_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="marks")


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    title: Mapped[str] = mapped_column(String(250))
    description: Mapped[str] = mapped_column(Text)
    due_date: Mapped[dt.date] = mapped_column(Date)
    created_by_faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    subject: Mapped["Subject"] = relationship(back_populates="assignments")


class StudyMaterial(Base):
    __tablename__ = "study_materials"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    title: Mapped[str] = mapped_column(String(250))
    file_path: Mapped[str] = mapped_column(String(500))
    uploaded_by_faculty_id: Mapped[int] = mapped_column(ForeignKey("faculty.id"))
    uploaded_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    subject: Mapped["Subject"] = relationship(back_populates="study_materials")
