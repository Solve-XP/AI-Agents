"""Admin Agent — university administration."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import merged
from app.agents.prompts.admin_prompt import ADMIN_AGENT_PROMPT


def _context_only(message: str, context: dict) -> dict:
    return merged(message, context)


class AdminAgent(BaseAgent):
    agent_key = "admin"
    display_name = "Admin Agent"
    description = "Helps administrators manage students, faculty, departments, subjects, fees, notices, and calendars."
    system_prompt = ADMIN_AGENT_PROMPT

    intent_rules = [
        IntentRule("create_department", ["create department", "new department", "add department"], "create_department", _context_only),
        IntentRule("create_student", ["create student", "add student", "new student", "register student"], "create_student", _context_only),
        IntentRule("create_faculty", ["create faculty", "add faculty", "new faculty", "hire faculty"], "create_faculty", _context_only),
        IntentRule("bulk_students", ["bulk import students", "import students", "upload students"], "bulk_import_students", _context_only),
        IntentRule("bulk_faculty", ["bulk import faculty", "import faculty", "upload faculty"], "bulk_import_faculty", _context_only),
        IntentRule("fee_structure", ["fee structure", "set fees", "define fees"], "create_fee_structure", _context_only),
        IntentRule("post_notice", ["post notice", "university notice", "announce to all"], "post_university_notice", _context_only),
        IntentRule("calendar_event", ["add calendar event", "add holiday", "add exam date", "calendar entry"], "create_calendar_event", _context_only),
        IntentRule("list_departments", ["list departments", "all departments", "show departments"], "list_departments", _context_only),
    ]
