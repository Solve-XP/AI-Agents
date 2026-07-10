"""
Placement repository.

Owns all SQLAlchemy queries for Training & Placement Agent data:
companies, drives, eligibility rules, interviews, placement documents.
Company name lookups are case-insensitive with a partial-match fallback
so a short natural-language mention (e.g. "Infosys") can resolve to a
longer registered company name.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.placement import (
    Company,
    Eligibility,
    Interview,
    PlacementDocument,
    PlacementDrive,
)


class PlacementRepository:
    # -------------------------------------------------------------- Companies
    def list_companies(self, db: Session) -> list[Company]:
        return list(db.execute(select(Company)).scalars().all())

    def create_company(self, db: Session, **kwargs) -> Company:
        company = Company(**kwargs)
        db.add(company)
        db.flush()
        return company

    def get_company_by_name(self, db: Session, name: str) -> Company | None:
        exact = db.execute(select(Company).where(Company.name.ilike(name))).scalar_one_or_none()
        if exact:
            return exact
        # Fall back to a partial, case-insensitive match so a short natural
        # -language mention like "Infosys" can still resolve to a company
        # named "Infosys Solutions Pvt Ltd" in the database.
        return db.execute(
            select(Company).where(Company.name.ilike(f"%{name}%"))
        ).scalars().first()

    def get_company_by_id(self, db: Session, company_id: int) -> Company | None:
        return db.get(Company, company_id)

    # ---------------------------------------------------------------- Drives
    def list_drives(self, db: Session, status: str | None = None) -> list[PlacementDrive]:
        stmt = select(PlacementDrive).order_by(PlacementDrive.drive_date)
        if status:
            stmt = stmt.where(PlacementDrive.status == status)
        return list(db.execute(stmt).scalars().all())

    def get_drive(self, db: Session, drive_id: int) -> PlacementDrive | None:
        return db.get(PlacementDrive, drive_id)

    def create_drive(self, db: Session, **kwargs) -> PlacementDrive:
        drive = PlacementDrive(**kwargs)
        db.add(drive)
        db.flush()
        return drive

    # ----------------------------------------------------------- Eligibility
    def get_eligibility_for_drive(self, db: Session, drive_id: int) -> Eligibility | None:
        return db.execute(
            select(Eligibility).where(Eligibility.drive_id == drive_id)
        ).scalar_one_or_none()

    def create_eligibility(self, db: Session, **kwargs) -> Eligibility:
        rule = Eligibility(**kwargs)
        db.add(rule)
        db.flush()
        return rule

    # ------------------------------------------------------------- Interviews
    def list_interviews_for_student(self, db: Session, student_id: int) -> list[Interview]:
        return list(
            db.execute(
                select(Interview).where(Interview.student_id == student_id)
            ).scalars().all()
        )

    def list_interviews_for_drive(self, db: Session, drive_id: int) -> list[Interview]:
        return list(
            db.execute(select(Interview).where(Interview.drive_id == drive_id)).scalars().all()
        )

    def schedule_interview(self, db: Session, **kwargs) -> Interview:
        interview = Interview(**kwargs)
        db.add(interview)
        db.flush()
        return interview

    def update_interview_result(self, db: Session, interview_id: int, result: str) -> Interview | None:
        interview = db.get(Interview, interview_id)
        if not interview:
            return None
        interview.result = result
        db.add(interview)
        db.flush()
        return interview

    # ------------------------------------------------------------- Documents
    def list_documents(self, db: Session, document_type: str | None = None) -> list[PlacementDocument]:
        stmt = select(PlacementDocument)
        if document_type:
            stmt = stmt.where(PlacementDocument.document_type == document_type)
        return list(db.execute(stmt).scalars().all())

    def add_document(self, db: Session, **kwargs) -> PlacementDocument:
        document = PlacementDocument(**kwargs)
        db.add(document)
        db.flush()
        return document


placement_repo = PlacementRepository()