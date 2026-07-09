"""
Seeds the PostgreSQL database with realistic relational demo data so
every agent's CRUD tools have real data to operate on immediately.

Run standalone with:
    python -m app.utils.seed_database
"""
from __future__ import annotations

import datetime as dt
import logging

from app.database import init_db, session_scope
from app.logging_config import configure_logging
from app.repositories.placement_repo import placement_repo
from app.repositories.university_repo import university_repo

logger = logging.getLogger(__name__)


def seed_database() -> None:
    configure_logging()
    init_db()

    with session_scope() as db:
        if university_repo.list_departments(db):
            logger.info("Database already contains data — skipping seed.")
            return

        # ---------------------------------------------------------- Departments
        cse = university_repo.create_department(db, code="CSE", name="Computer Science & Engineering")
        ece = university_repo.create_department(db, code="ECE", name="Electronics & Communication Engineering")
        mech = university_repo.create_department(db, code="MECH", name="Mechanical Engineering")

        # -------------------------------------------------------------- Faculty
        f1 = university_repo.create_faculty(
            db, employee_code="FAC-CSE-01", name="Dr. Rohan Mehta", email="rohan.mehta@gitc.edu",
            department_id=cse.id, designation="Professor", is_hod=True, specialization="Operating Systems",
        )
        f2 = university_repo.create_faculty(
            db, employee_code="FAC-CSE-02", name="Dr. Ananya Iyer", email="ananya.iyer@gitc.edu",
            department_id=cse.id, designation="Associate Professor", specialization="Data Structures & Algorithms",
        )
        f3 = university_repo.create_faculty(
            db, employee_code="FAC-ECE-01", name="Dr. Vikram Rao", email="vikram.rao@gitc.edu",
            department_id=ece.id, designation="Professor", is_hod=True, specialization="Embedded Systems",
        )
        university_repo.create_faculty(
            db, employee_code="FAC-MECH-01", name="Dr. Sunita Desai", email="sunita.desai@gitc.edu",
            department_id=mech.id, designation="Professor", is_hod=True, specialization="Thermodynamics",
        )

        cse.hod_faculty_id = f1.id
        ece.hod_faculty_id = f3.id

        # ------------------------------------------------------------- Subjects
        os_subject = university_repo.create_subject(db, code="CS501", name="Operating Systems", department_id=cse.id, semester=5, credits=4, faculty_id=f1.id)
        dsa_subject = university_repo.create_subject(db, code="CS502", name="Data Structures & Algorithms", department_id=cse.id, semester=5, credits=4, faculty_id=f2.id)
        dbms_subject = university_repo.create_subject(db, code="CS503", name="Database Management Systems", department_id=cse.id, semester=5, credits=4, faculty_id=f2.id)
        university_repo.create_subject(db, code="EC501", name="Embedded Systems", department_id=ece.id, semester=5, credits=4, faculty_id=f3.id)

        # ------------------------------------------------------------- Students
        students = []
        student_data = [
            ("CSE2201", "Aarav Sharma", "aarav.sharma@student.gitc.edu", cse.id),
            ("CSE2202", "Diya Patel", "diya.patel@student.gitc.edu", cse.id),
            ("CSE2203", "Ishaan Gupta", "ishaan.gupta@student.gitc.edu", cse.id),
            ("ECE2201", "Kabir Nair", "kabir.nair@student.gitc.edu", ece.id),
            ("ECE2202", "Meera Reddy", "meera.reddy@student.gitc.edu", ece.id),
            ("MECH2201", "Aditya Kulkarni", "aditya.kulkarni@student.gitc.edu", mech.id),
        ]
        for roll, name, email, dept_id in student_data:
            s = university_repo.create_student(
                db, roll_number=roll, name=name, email=email, department_id=dept_id,
                semester=5, year_of_admission=2024,
            )
            students.append(s)

        # ---------------------------------------------------------------- Marks
        for s in students[:3]:  # CSE students get marks in CSE subjects
            for subject, base in [(os_subject, 78), (dsa_subject, 82), (dbms_subject, 75)]:
                university_repo.add_mark(
                    db, student_id=s.id, subject_id=subject.id, exam_type="internal1",
                    marks_obtained=base, max_marks=100, entered_by_faculty_id=f1.id,
                )
                university_repo.add_mark(
                    db, student_id=s.id, subject_id=subject.id, exam_type="internal2",
                    marks_obtained=base + 4, max_marks=100, entered_by_faculty_id=f1.id,
                )

        # ------------------------------------------------------------ Attendance
        today = dt.date.today()
        for s in students[:3]:
            for day_offset in range(10):
                status = "present" if day_offset % 5 != 0 else "absent"
                university_repo.mark_attendance(
                    db, student_id=s.id, subject_id=os_subject.id,
                    date=today - dt.timedelta(days=day_offset), status=status,
                    marked_by_faculty_id=f1.id,
                )

        # ----------------------------------------------------------------- Fees
        fee_cse = university_repo.create_fee_structure(
            db, department_id=cse.id, semester=5, academic_year="2026-27",
            tuition_fee=65000, exam_fee=3000, hostel_fee=28000, library_fee=1500,
            total_fee=97500, due_date=dt.date(2026, 7, 31),
        )
        university_repo.record_fee_payment(
            db, student_id=students[0].id, fee_structure_id=fee_cse.id,
            amount_paid=97500, status="paid", transaction_ref="TXN-0001",
        )
        university_repo.record_fee_payment(
            db, student_id=students[1].id, fee_structure_id=fee_cse.id,
            amount_paid=50000, status="partial", transaction_ref="TXN-0002",
        )

        # -------------------------------------------------------------- Notices
        university_repo.create_notice(
            db, title="Semester Registration Open", body="Registration for the odd semester is now open through the student portal.",
            scope="university", department_id=None, posted_by_role="admin",
        )
        university_repo.create_notice(
            db, title="CSE Department Project Expo", body="The CSE department will host its annual project expo next month.",
            scope="department", department_id=cse.id, posted_by_role="hod",
        )

        # ------------------------------------------------------------- Calendar
        university_repo.create_calendar_event(
            db, title="Mid-Semester Examinations", event_type="exam",
            start_date=dt.date(2026, 9, 1), end_date=dt.date(2026, 9, 10),
            description="Internal assessment 1 examinations across all departments",
        )
        university_repo.create_calendar_event(
            db, title="End-Semester Examinations", event_type="exam",
            start_date=dt.date(2026, 12, 1), end_date=dt.date(2026, 12, 15),
            description="Final end-semester examinations",
        )

        # ------------------------------------------------------------ Timetable
        university_repo.create_timetable_entry(
            db, department_id=cse.id, semester=5, day_of_week="Monday", period_number=1,
            start_time="09:00", end_time="09:50", subject_id=os_subject.id, faculty_id=f1.id, room="LH-101",
        )
        university_repo.create_timetable_entry(
            db, department_id=cse.id, semester=5, day_of_week="Monday", period_number=2,
            start_time="09:50", end_time="10:40", subject_id=dsa_subject.id, faculty_id=f2.id, room="LH-101",
        )

        # --------------------------------------------------------- Assignments
        university_repo.create_assignment(
            db, subject_id=os_subject.id, title="Deadlock Avoidance Simulation",
            description="Implement the Banker's Algorithm and demonstrate a safe vs. unsafe state.",
            due_date=today + dt.timedelta(days=10), created_by_faculty_id=f1.id,
        )

        # ---------------------------------------------------------- Placements
        company1 = placement_repo.create_company(db, name="NimbusTech Solutions", industry="Software", hr_contact_email="hr@nimbustech.example")
        company2 = placement_repo.create_company(db, name="Vertex Analytics", industry="Data Analytics", hr_contact_email="hr@vertexanalytics.example")

        drive1 = placement_repo.create_drive(
            db, company_id=company1.id, role_title="Software Engineer", package_lpa=12.5,
            drive_date=today + dt.timedelta(days=30), registration_deadline=today + dt.timedelta(days=20),
            status="upcoming", description="Full-stack software engineering role for final-year students.",
        )
        placement_repo.create_eligibility(
            db, drive_id=drive1.id, min_cgpa=7.0, max_backlogs=0, eligible_departments="CSE,ECE", min_semester=5,
        )
        drive2 = placement_repo.create_drive(
            db, company_id=company2.id, role_title="Data Analyst", package_lpa=9.0,
            drive_date=today + dt.timedelta(days=40), registration_deadline=today + dt.timedelta(days=25),
            status="upcoming", description="Data analytics role focused on business intelligence.",
        )
        placement_repo.create_eligibility(
            db, drive_id=drive2.id, min_cgpa=6.5, max_backlogs=1, eligible_departments="CSE,MECH", min_semester=5,
        )
        placement_repo.schedule_interview(
            db, drive_id=drive1.id, student_id=students[0].id, round_name="technical",
            scheduled_at=dt.datetime.combine(today + dt.timedelta(days=32), dt.time(10, 0)),
        )
        placement_repo.add_document(
            db, title="NimbusTech Offer Letter Template", file_path="data/tp/placement_notices.pdf", document_type="notice",
            company_id=company1.id,
        )

    logger.info("Database seeded successfully with realistic demo data.")


if __name__ == "__main__":
    seed_database()
