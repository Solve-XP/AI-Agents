"""Student Agent — student self-service."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.student_prompt import STUDENT_AGENT_PROMPT


class StudentAgent(BaseAgent):
    agent_key = "student"
    display_name = "Student Agent"
    description = "Helps students with profile, marks, GPA, attendance, fees, timetable, and assignments."
    system_prompt = STUDENT_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "get_profile",
            ["profile", "my details", "who am i", "my info", "about me", "my account", "my information"],
            "get_student_profile",
            build_params,
        ),
        IntentRule(
            "get_marks",
            ["marks", "grade", "grades", "score", "scores", "exam result", "results", "marksheet", "mark sheet"],
            "get_student_marks",
            build_params,
        ),
        IntentRule(
            "get_gpa",
            ["gpa", "cgpa", "overall performance", "grade point", "aggregate"],
            "get_student_gpa",
            build_params,
        ),
        IntentRule(
            "get_attendance",
            ["attendance", "present", "absent", "attendance percentage", "attendance record"],
            "get_student_attendance",
            build_params,
        ),
        IntentRule(
            "get_fees",
            ["fee", "fees", "payment", "due amount", "fee status", "fee due", "outstanding fee", "balance fee"],
            "get_student_fees",
            build_params,
        ),
        IntentRule(
            "get_timetable",
            ["timetable", "time table", "class timing", "periods", "class schedule", "weekly schedule"],
            "get_student_timetable",
            build_params,
        ),
        IntentRule(
            "get_assignments",
            ["assignment", "assignments", "homework", "submission deadline", "pending assignment", "due assignment"],
            "get_student_assignments",
            build_params,
        ),
    ]