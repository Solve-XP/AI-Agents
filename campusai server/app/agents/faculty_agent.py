"""Faculty Agent — academic management for faculty members."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import extract_all_codes, merged
from app.agents.prompts.faculty_prompt import FACULTY_AGENT_PROMPT


def _context_only(message: str, context: dict) -> dict:
    # A faculty message often names a student and a subject in the same
    # sentence, e.g. "enter marks for CSE2201 in CS501" — the first
    # code-like token is treated as the student's roll number and the
    # second (if any) as the subject code. Explicit values already present
    # in `context` always take precedence (handled by `merged`).
    codes = extract_all_codes(message)
    roll_number = codes[0] if len(codes) >= 1 else None
    subject_code = codes[1] if len(codes) >= 2 else None
    return merged(message, context, roll_number=roll_number, subject_code=subject_code)


class FacultyAgent(BaseAgent):
    agent_key = "faculty"
    display_name = "Faculty Agent"
    description = "Helps faculty manage marks, attendance, assignments, study materials, and lesson planning."
    system_prompt = FACULTY_AGENT_PROMPT

    intent_rules = [
        IntentRule("enter_marks", ["enter marks", "record marks", "update marks", "add marks"], "enter_marks", _context_only),
        IntentRule("mark_attendance", ["mark attendance", "attendance for", "present today", "absent today"], "mark_attendance", _context_only),
        IntentRule("bulk_attendance", ["bulk attendance", "attendance for the class", "attendance for all"], "bulk_mark_attendance", _context_only),
        IntentRule("create_assignment", ["create assignment", "new assignment", "assign homework"], "create_assignment", _context_only),
        IntentRule("upload_material", ["upload material", "study material", "upload notes", "share notes"], "upload_study_material", _context_only),
        IntentRule("roster", ["class roster", "list of students", "student roster", "who is enrolled"], "get_subject_roster", _context_only),
        IntentRule("lesson_plan", ["lesson plan", "plan the lesson", "teaching plan"], "create_lesson_plan", _context_only),
    ]