"""Student Agent — student self-service."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import extract_roll_number, merged
from app.agents.prompts.student_prompt import STUDENT_AGENT_PROMPT


def _student_id_params(message: str, context: dict) -> dict:
    return merged(message, context, roll_number=extract_roll_number(message))


class StudentAgent(BaseAgent):
    agent_key = "student"
    display_name = "Student Agent"
    description = "Helps students with profile, marks, GPA, attendance, fees, timetable, and assignments."
    system_prompt = STUDENT_AGENT_PROMPT

    intent_rules = [
        IntentRule("get_profile", ["profile", "my details", "who am i", "my info"], "get_student_profile", _student_id_params),
        IntentRule("get_marks", ["marks", "grade", "score", "exam result"], "get_student_marks", _student_id_params),
        IntentRule("get_gpa", ["gpa", "cgpa", "overall performance"], "get_student_gpa", _student_id_params),
        IntentRule("get_attendance", ["attendance", "present", "absent"], "get_student_attendance", _student_id_params),
        IntentRule("get_fees", ["fee", "fees", "payment", "due amount"], "get_student_fees", _student_id_params),
        IntentRule("get_timetable", ["timetable", "schedule", "class timing", "periods"], "get_student_timetable", _student_id_params),
        IntentRule("get_assignments", ["assignment", "homework", "submission deadline"], "get_student_assignments", _student_id_params),
    ]
