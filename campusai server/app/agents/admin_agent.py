"""Admin Agent — university administration."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.admin_prompt import ADMIN_AGENT_PROMPT


class AdminAgent(BaseAgent):
    agent_key = "admin"
    display_name = "Admin Agent"
    description = "Helps administrators manage students, faculty, departments, subjects, fees, notices, and calendars."
    system_prompt = ADMIN_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "create_department",
            ["create department", "new department", "add department"],
            "create_department",
            build_params,
        ),
        IntentRule(
            "create_student",
            ["create student", "add student", "new student", "register student", "enroll student", "admit student"],
            "create_student",
            build_params,
        ),
        IntentRule(
            "create_faculty",
            ["create faculty", "add faculty", "new faculty", "hire faculty", "onboard faculty"],
            "create_faculty",
            build_params,
        ),
        IntentRule(
            "bulk_students",
            ["bulk import students", "import students", "upload students", "bulk add students"],
            "bulk_import_students",
            build_params,
        ),
        IntentRule(
            "bulk_faculty",
            ["bulk import faculty", "import faculty", "upload faculty", "bulk add faculty"],
            "bulk_import_faculty",
            build_params,
        ),
        IntentRule(
            "fee_structure",
            ["fee structure", "set fees", "define fees", "update fee structure"],
            "create_fee_structure",
            build_params,
        ),
        IntentRule(
            "post_notice",
            ["post notice", "university notice", "announce to all", "broadcast notice"],
            "post_university_notice",
            build_params,
        ),
        IntentRule(
            "calendar_event",
            ["add calendar event", "add holiday", "add exam date", "calendar entry", "academic calendar update"],
            "create_calendar_event",
            build_params,
        ),
        IntentRule(
            "list_departments",
            ["list departments", "all departments", "show departments"],
            "list_departments",
            build_params,
        ),
    ]