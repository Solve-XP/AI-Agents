"""HOD Agent — department management."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import merged
from app.agents.prompts.hod_prompt import HOD_AGENT_PROMPT


def _context_only(message: str, context: dict) -> dict:
    return merged(message, context)


class HODAgent(BaseAgent):
    agent_key = "hod"
    display_name = "HOD Agent"
    description = "Helps department heads manage curriculum, timetables, faculty workload, and departmental reports."
    system_prompt = HOD_AGENT_PROMPT

    intent_rules = [
        IntentRule("create_timetable", ["create timetable", "add timetable slot", "schedule a class"], "create_timetable_entry", _context_only),
        IntentRule("get_timetable", ["department timetable", "view timetable", "show timetable"], "get_department_timetable", _context_only),
        IntentRule("curriculum", ["curriculum", "add subject", "new course", "manage subject"], "manage_curriculum", _context_only),
        IntentRule("workload", ["workload", "faculty load", "teaching load"], "faculty_workload_report", _context_only),
        IntentRule("post_notice", ["post notice", "department notice", "announce"], "post_department_notice", _context_only),
        IntentRule("dept_report", ["department report", "department summary", "department overview"], "department_report", _context_only),
    ]
