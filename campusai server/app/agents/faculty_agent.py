"""Faculty Agent — academic management for faculty members."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.faculty_prompt import FACULTY_AGENT_PROMPT


class FacultyAgent(BaseAgent):
    agent_key = "faculty"
    display_name = "Faculty Agent"
    description = "Helps faculty manage marks, attendance, assignments, study materials, and lesson planning."
    system_prompt = FACULTY_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "enter_marks",
            ["enter marks", "record marks", "update marks", "add marks", "give marks", "submit marks", "enter grade", "marks for"],
            "enter_marks",
            build_params,
        ),
        IntentRule(
            "mark_attendance",
            ["mark attendance", "attendance for", "present today", "absent today", "mark present", "mark absent", "take attendance"],
            "mark_attendance",
            build_params,
        ),
        IntentRule(
            "bulk_attendance",
            ["bulk attendance", "attendance for the class", "attendance for all", "attendance for everyone", "class attendance"],
            "bulk_mark_attendance",
            build_params,
        ),
        IntentRule(
            "create_assignment",
            ["create assignment", "new assignment", "assign homework", "give assignment", "post assignment"],
            "create_assignment",
            build_params,
        ),
        IntentRule(
            "upload_material",
            ["upload material", "study material", "upload notes", "share notes", "post material", "upload resource"],
            "upload_study_material",
            build_params,
        ),
        IntentRule(
            "roster",
            ["class roster", "list of students", "student roster", "who is enrolled", "enrolled students", "class list"],
            "get_subject_roster",
            build_params,
        ),
        IntentRule(
            "lesson_plan",
            ["lesson plan", "plan the lesson", "teaching plan", "weekly plan"],
            "create_lesson_plan",
            build_params,
        ),
    ]