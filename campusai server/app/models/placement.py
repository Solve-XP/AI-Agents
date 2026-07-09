"""
Training & Placement domain models.

Ownership: Training & Placement Agent owns all data in this module.
"""
import datetime as dt

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    industry: Mapped[str] = mapped_column(String(100))
    website: Mapped[str | None] = mapped_column(String(200), nullable=True)
    hr_contact_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    drives: Mapped[list["PlacementDrive"]] = relationship(back_populates="company")


class PlacementDrive(Base):
    __tablename__ = "placement_drives"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    role_title: Mapped[str] = mapped_column(String(200))
    package_lpa: Mapped[float] = mapped_column(Numeric(6, 2))
    drive_date: Mapped[dt.date] = mapped_column(Date)
    registration_deadline: Mapped[dt.date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="upcoming")  # upcoming|ongoing|completed
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    company: Mapped["Company"] = relationship(back_populates="drives")
    eligibility_rules: Mapped[list["Eligibility"]] = relationship(back_populates="drive")
    interviews: Mapped[list["Interview"]] = relationship(back_populates="drive")


class Eligibility(Base):
    __tablename__ = "eligibility_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    drive_id: Mapped[int] = mapped_column(ForeignKey("placement_drives.id"))
    min_cgpa: Mapped[float] = mapped_column(Numeric(4, 2), default=6.0)
    max_backlogs: Mapped[int] = mapped_column(default=0)
    eligible_departments: Mapped[str] = mapped_column(String(300))  # comma separated dept codes
    min_semester: Mapped[int] = mapped_column(default=6)

    drive: Mapped["PlacementDrive"] = relationship(back_populates="eligibility_rules")


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    drive_id: Mapped[int] = mapped_column(ForeignKey("placement_drives.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    round_name: Mapped[str] = mapped_column(String(100))  # aptitude|technical|hr
    scheduled_at: Mapped[dt.datetime] = mapped_column(DateTime)
    result: Mapped[str] = mapped_column(String(20), default="scheduled")  # scheduled|pass|fail|selected

    drive: Mapped["PlacementDrive"] = relationship(back_populates="interviews")


class PlacementDocument(Base):
    __tablename__ = "placement_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(250))
    file_path: Mapped[str] = mapped_column(String(500))
    document_type: Mapped[str] = mapped_column(String(50))  # offer_letter|notice|brochure
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"), nullable=True)
    uploaded_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
