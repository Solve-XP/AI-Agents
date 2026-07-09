"""
Generates realistic demo documents into the `data/` directory so the
ingestion pipeline has real material to chunk, embed, and index right
after a fresh checkout — no manual data entry required.

Run standalone with:
    python -m app.utils.generate_demo_files
"""
from __future__ import annotations

import csv
import os

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors

from app.config import settings

DATA_ROOT = settings.data_root


def _path(scope: str, filename: str) -> str:
    scope_dir = os.path.join(DATA_ROOT, scope)
    os.makedirs(scope_dir, exist_ok=True)
    return os.path.join(scope_dir, filename)


def _styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(name="Body", parent=styles["Normal"], spaceAfter=8, leading=15)
    )
    return styles


def _build_pdf(filepath: str, title: str, sections: list[tuple[str, str]]) -> None:
    """sections: list of (heading, body_paragraph_text)"""
    styles = _styles()
    doc = SimpleDocTemplate(filepath, pagesize=letter, topMargin=0.9 * inch, bottomMargin=0.9 * inch)
    story = [Paragraph(title, styles["Title"]), Spacer(1, 16)]
    for heading, body in sections:
        story.append(Paragraph(heading, styles["Heading2"]))
        story.append(Spacer(1, 6))
        for para in body.split("\n\n"):
            story.append(Paragraph(para.strip(), styles["Body"]))
        story.append(Spacer(1, 12))
    doc.build(story)


# --------------------------------------------------------------------------- shared
def generate_shared_docs() -> None:
    _build_pdf(
        _path("shared", "university_notices.pdf"),
        "Greenfield Institute of Technology — University Notices",
        [
            (
                "Notice: Revised Academic Session Timings",
                "Effective from the upcoming semester, all lecture sessions will begin at 9:00 AM "
                "instead of 9:30 AM to accommodate the expanded laboratory schedule. Students and "
                "faculty are requested to plan their commute accordingly.\n\n"
                "The change applies uniformly across all departments and will remain in effect for "
                "the full academic year unless revised by the Academic Council.",
            ),
            (
                "Notice: Library Extended Hours During Examinations",
                "The Central Library will remain open until midnight during the two weeks preceding "
                "end-semester examinations. Students are encouraged to make use of the silent study "
                "rooms on the second floor, which can be reserved through the library portal.",
            ),
            (
                "Notice: Annual Technical Symposium 'Innovate 2026'",
                "The Institute will host its annual technical symposium featuring project "
                "exhibitions, hackathons, and guest lectures from industry leaders. All departments "
                "are encouraged to nominate outstanding student projects for the exhibition track.",
            ),
        ],
    )

    _build_pdf(
        _path("shared", "academic_policies.pdf"),
        "Academic Policies and Code of Conduct",
        [
            (
                "Attendance Policy",
                "A minimum of 75% attendance is mandatory in each registered subject for a student "
                "to be eligible to sit for the end-semester examination. Students falling short of "
                "this requirement due to documented medical emergencies may petition the Head of "
                "Department for condonation, subject to a minimum of 65% attendance.",
            ),
            (
                "Examination and Grading Policy",
                "Each subject is evaluated through two internal assessments (20 marks each) and one "
                "end-semester examination (60 marks), totaling 100 marks. Final grades are computed "
                "on a 10-point GPA scale. A minimum of 40 marks overall is required to pass a subject.",
            ),
            (
                "Academic Integrity",
                "Plagiarism, unauthorized collaboration on individual assignments, and the use of "
                "unauthorized material during examinations constitute academic misconduct. Confirmed "
                "cases are referred to the Academic Discipline Committee and may result in penalties "
                "ranging from grade reduction to suspension.",
            ),
        ],
    )


# --------------------------------------------------------------------------- student
def generate_student_docs() -> None:
    _build_pdf(
        _path("student", "syllabus_computer_science.pdf"),
        "B.Tech Computer Science & Engineering — Semester 5 Syllabus",
        [
            (
                "Unit 1: Process Management",
                "Introduces the concept of a process as a program in execution, covering process "
                "states, process control blocks, and context switching. Discusses process creation "
                "and termination, and the distinction between processes and threads.",
            ),
            (
                "Unit 2: CPU Scheduling",
                "Covers scheduling criteria (turnaround time, waiting time, throughput) and "
                "algorithms including First-Come-First-Served, Shortest Job First, Priority "
                "Scheduling, and Round Robin. Includes comparative analysis through Gantt charts.",
            ),
            (
                "Unit 3: Operating System — Memory Management and Deadlocks",
                "Explains contiguous and non-contiguous memory allocation, paging, segmentation, "
                "and virtual memory using demand paging and page replacement algorithms (FIFO, LRU, "
                "Optimal). Covers deadlock characterization (mutual exclusion, hold-and-wait, no "
                "preemption, circular wait), deadlock prevention, avoidance using the Banker's "
                "Algorithm, and deadlock detection and recovery strategies. This unit forms the "
                "conceptual foundation for understanding how modern operating systems safely share "
                "limited resources among competing processes.",
            ),
            (
                "Unit 4: File Systems",
                "Discusses file concepts, access methods, directory structures, and file system "
                "implementation including allocation methods (contiguous, linked, indexed) and "
                "free-space management.",
            ),
            (
                "Unit 5: I/O Systems and Case Studies",
                "Covers I/O hardware, application I/O interfaces, kernel I/O subsystems, and a "
                "comparative case study of process and memory management in Linux and Windows.",
            ),
        ],
    )

    _build_pdf(
        _path("student", "course_notes_data_structures.pdf"),
        "Course Notes — Data Structures and Algorithms",
        [
            (
                "Arrays and Linked Lists",
                "Arrays provide constant-time indexed access but costly insertion/deletion, while "
                "singly and doubly linked lists trade indexed access for efficient insertion and "
                "deletion at arbitrary positions.",
            ),
            (
                "Trees and Balanced Search Trees",
                "Binary search trees support average-case logarithmic search, insertion, and "
                "deletion. Self-balancing variants such as AVL trees and Red-Black trees guarantee "
                "logarithmic height in the worst case through rotation operations.",
            ),
            (
                "Graph Algorithms",
                "Covers breadth-first and depth-first traversal, shortest-path algorithms (Dijkstra, "
                "Bellman-Ford), and minimum spanning tree algorithms (Prim's, Kruskal's).",
            ),
        ],
    )


def generate_student_csvs() -> None:
    with open(_path("student", "academic_calendar.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["title", "event_type", "start_date", "end_date", "description"])
        writer.writerows(
            [
                ["Semester Registration", "deadline", "2026-07-15", "2026-07-20", "Online registration window for the odd semester"],
                ["Mid-Semester Examinations", "exam", "2026-09-01", "2026-09-10", "Internal assessment 1 examinations across all departments"],
                ["Independence Day", "holiday", "2026-08-15", "2026-08-15", "National holiday — institute closed"],
                ["Technical Symposium Innovate 2026", "event", "2026-10-05", "2026-10-07", "Annual technical symposium and project exhibition"],
                ["End-Semester Examinations", "exam", "2026-12-01", "2026-12-15", "Final end-semester examinations"],
                ["Winter Break", "holiday", "2026-12-20", "2027-01-02", "Winter vacation for all students and faculty"],
            ]
        )

    with open(_path("student", "timetable_reference.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["department", "semester", "day", "period", "start_time", "end_time", "subject"])
        writer.writerows(
            [
                ["CSE", 5, "Monday", 1, "09:00", "09:50", "Operating Systems"],
                ["CSE", 5, "Monday", 2, "09:50", "10:40", "Data Structures & Algorithms"],
                ["CSE", 5, "Tuesday", 1, "09:00", "09:50", "Database Management Systems"],
                ["CSE", 5, "Wednesday", 3, "10:50", "11:40", "Computer Networks"],
                ["CSE", 5, "Thursday", 1, "09:00", "09:50", "Operating Systems Lab"],
            ]
        )

    with open(_path("student", "fee_structure_reference.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["department", "semester", "academic_year", "tuition_fee", "exam_fee", "hostel_fee", "library_fee", "total_fee", "due_date"])
        writer.writerows(
            [
                ["CSE", 5, "2026-27", 65000, 3000, 28000, 1500, 97500, "2026-07-31"],
                ["ECE", 5, "2026-27", 60000, 3000, 28000, 1500, 92500, "2026-07-31"],
                ["MECH", 5, "2026-27", 58000, 3000, 28000, 1500, 90500, "2026-07-31"],
            ]
        )


# --------------------------------------------------------------------------- faculty
def generate_faculty_docs() -> None:
    _build_pdf(
        _path("faculty", "faculty_handbook.pdf"),
        "Faculty Handbook — Academic Year 2026-27",
        [
            (
                "Marks Entry Procedure",
                "Faculty must enter internal assessment marks within five working days of the "
                "examination date. Marks entered through the Faculty Agent are immediately visible "
                "to students and are included in GPA calculations.",
            ),
            (
                "Attendance Recording Guidelines",
                "Attendance must be recorded within the same class period. Bulk attendance entry is "
                "supported for full-class marking, with individual corrections permitted within 48 "
                "hours of the original entry.",
            ),
            (
                "Study Material and Assignment Guidelines",
                "Faculty are encouraged to upload lecture notes and reference material promptly "
                "after each session. Assignments should specify a clear due date and be announced to "
                "students through the notice system.",
            ),
            (
                "Lesson Planning",
                "Each faculty member is expected to submit a semester lesson plan mapping syllabus "
                "units to weekly sessions, enabling the Head of Department to monitor curriculum "
                "coverage and plan makeup sessions if needed.",
            ),
        ],
    )

    _build_pdf(
        _path("faculty", "course_notes_operating_systems.pdf"),
        "Faculty Course Notes — Operating Systems (Unit 3: Memory Management & Deadlocks)",
        [
            (
                "Teaching Notes: Memory Management",
                "Emphasize the trade-off between internal fragmentation in fixed-size paging and "
                "external fragmentation in variable-size segmentation. Use a worked example of page "
                "table translation to reinforce the virtual-to-physical address mapping.",
            ),
            (
                "Teaching Notes: Deadlocks",
                "Present the four necessary conditions for deadlock with a real-world analogy (e.g. "
                "traffic gridlock) before introducing the Banker's Algorithm. A classroom exercise "
                "computing the safety of a given resource-allocation state is recommended.",
            ),
        ],
    )


# --------------------------------------------------------------------------- hod
def generate_hod_docs() -> None:
    _build_pdf(
        _path("hod", "department_reports_cse.pdf"),
        "Department of Computer Science & Engineering — Annual Report Summary",
        [
            (
                "Curriculum Review",
                "The department curriculum committee reviewed the Semester 5 syllabus and "
                "recommended incorporating a new elective on Cloud Computing starting the next "
                "academic year, replacing an outdated elective on legacy database systems.",
            ),
            (
                "Faculty Workload Distribution",
                "Workload was rebalanced this semester to ensure no faculty member exceeds 16 "
                "contact hours per week, in line with the Institute's revised workload policy.",
            ),
            (
                "Placement Coordination",
                "The department worked closely with the Training & Placement cell to align final-year "
                "project timelines with the placement drive calendar, minimizing scheduling conflicts.",
            ),
        ],
    )

    _build_pdf(
        _path("hod", "curriculum_policy.pdf"),
        "Departmental Curriculum Policy",
        [
            (
                "Subject Credit Framework",
                "Core subjects carry 4 credits, laboratory courses carry 2 credits, and electives "
                "carry 3 credits. A minimum of 20 credits per semester is required for a student to "
                "be considered full-time.",
            ),
            (
                "Elective Approval Process",
                "New electives must be proposed by a faculty member, reviewed by the departmental "
                "curriculum committee, and approved by the Head of Department before being added to "
                "the subject catalog.",
            ),
        ],
    )


# --------------------------------------------------------------------------- tp
def generate_tp_docs() -> None:
    _build_pdf(
        _path("tp", "placement_notices.pdf"),
        "Training & Placement Cell — Notices",
        [
            (
                "Notice: Pre-Placement Talk — NimbusTech Solutions",
                "NimbusTech Solutions will conduct a pre-placement talk for final-year students "
                "across CSE and ECE departments. Attendance is mandatory for students intending to "
                "sit for the subsequent placement drive.",
            ),
            (
                "Notice: Resume Submission Deadline",
                "All students registering for the upcoming placement season must submit their "
                "updated resumes through the placement portal at least one week before their first "
                "scheduled drive.",
            ),
            (
                "Notice: Mock Interview Sessions",
                "The Training & Placement cell will conduct mock technical and HR interview sessions "
                "for all registered students to help them prepare for upcoming company drives.",
            ),
        ],
    )

    with open(_path("tp", "company_eligibility.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["company", "role", "package_lpa", "min_cgpa", "max_backlogs", "eligible_departments", "min_semester"])
        writer.writerows(
            [
                ["NimbusTech Solutions", "Software Engineer", 12.5, 7.0, 0, "CSE,ECE", 6],
                ["Vertex Analytics", "Data Analyst", 9.0, 6.5, 1, "CSE,MECH", 6],
                ["OrbitalWorks Robotics", "Embedded Systems Engineer", 10.0, 7.0, 0, "ECE,MECH", 6],
                ["Cascade Financial Systems", "Associate Software Developer", 8.5, 6.0, 2, "CSE,ECE,MECH", 6],
            ]
        )


# --------------------------------------------------------------------------- admin
def generate_admin_docs() -> None:
    _build_pdf(
        _path("admin", "circulars.pdf"),
        "Administrative Circulars",
        [
            (
                "Circular: Bulk Data Import Procedure",
                "Departments wishing to onboard a new batch of students or faculty should submit "
                "records via the standard CSV template to the Admin Agent's bulk import endpoint. "
                "All imported records are validated for unique roll numbers and employee codes.",
            ),
            (
                "Circular: Fee Structure Revision",
                "The Finance Committee has approved a revised fee structure for the 2026-27 academic "
                "year, reflecting a moderate increase in hostel fees to cover renovation costs.",
            ),
        ],
    )

    with open(_path("admin", "student_master_reference.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["roll_number", "name", "email", "department_code", "semester", "year_of_admission"])
        writer.writerows(
            [
                ["CSE2201", "Aarav Sharma", "aarav.sharma@student.gitc.edu", "CSE", 5, 2024],
                ["CSE2202", "Diya Patel", "diya.patel@student.gitc.edu", "CSE", 5, 2024],
                ["ECE2201", "Kabir Nair", "kabir.nair@student.gitc.edu", "ECE", 5, 2024],
            ]
        )

    with open(_path("admin", "faculty_master_reference.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["employee_code", "name", "email", "department_code", "designation", "specialization"])
        writer.writerows(
            [
                ["FAC-CSE-01", "Dr. Rohan Mehta", "rohan.mehta@gitc.edu", "CSE", "Professor", "Operating Systems"],
                ["FAC-CSE-02", "Dr. Ananya Iyer", "ananya.iyer@gitc.edu", "CSE", "Associate Professor", "Data Structures"],
                ["FAC-ECE-01", "Dr. Vikram Rao", "vikram.rao@gitc.edu", "ECE", "Professor", "Embedded Systems"],
            ]
        )


# --------------------------------------------------------------------------- director
def generate_director_docs() -> None:
    _build_pdf(
        _path("director", "executive_briefing_template.pdf"),
        "Director's Office — Executive Briefing Reference",
        [
            (
                "Purpose",
                "This reference document outlines the standard KPIs tracked for the Director's "
                "quarterly briefing: total enrollment, department-wise academic performance, overall "
                "attendance, fee collection, and placement outcomes.",
            ),
            (
                "Reporting Cadence",
                "KPI dashboards are refreshed in real time as Admin, Faculty, HOD, and Training & "
                "Placement agents update underlying records, ensuring the Director always views "
                "current data rather than a stale snapshot.",
            ),
        ],
    )


def generate_all() -> None:
    generate_shared_docs()
    generate_student_docs()
    generate_student_csvs()
    generate_faculty_docs()
    generate_hod_docs()
    generate_tp_docs()
    generate_admin_docs()
    generate_director_docs()
    print(f"Demo documents generated under: {DATA_ROOT}")


if __name__ == "__main__":
    generate_all()
