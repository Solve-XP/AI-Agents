"""HOD Agent — department management."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.hod_prompt import HOD_AGENT_PROMPT


class HODAgent(BaseAgent):
    agent_key = "hod"
    display_name = "HOD Agent"
    description = "Helps department heads manage curriculum, timetables, faculty workload, and departmental reports."
    system_prompt = HOD_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "create_timetable",
            ["create timetable", "add timetable slot", "schedule a class", "add class slot", "new timetable entry"],
            "create_timetable_entry",
            build_params,
        ),
        IntentRule(
            "get_timetable",
            ["department timetable", "view timetable", "show timetable", "current timetable"],
            "get_department_timetable",
            build_params,
        ),
        IntentRule(
            "curriculum",
            ["curriculum", "add subject", "new course", "manage subject", "update curriculum", "new subject"],
            "manage_curriculum",
            build_params,
        ),
        IntentRule(
            "workload",
            ["workload", "faculty load", "teaching load", "workload report"],
            "faculty_workload_report",
            build_params,
        ),
        IntentRule(
            "post_notice",
            ["post notice", "department notice", "announce", "department announcement", "notify department"],
            "post_department_notice",
            build_params,
        ),
        IntentRule(
            "dept_report",
            ["department report", "department summary", "department overview", "department statistics"],
            "department_report",
            build_params,
        ),
    ]