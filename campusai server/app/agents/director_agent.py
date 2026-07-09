"""Director Agent — university-wide analytics and executive insights."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import merged
from app.agents.prompts.director_prompt import DIRECTOR_AGENT_PROMPT


def _context_only(message: str, context: dict) -> dict:
    return merged(message, context)


class DirectorAgent(BaseAgent):
    agent_key = "director"
    display_name = "Director Agent"
    description = "Provides university-wide analytics, KPIs, dashboards, and executive reports."
    system_prompt = DIRECTOR_AGENT_PROMPT

    intent_rules = [
        IntentRule("kpi_dashboard", ["dashboard", "kpi", "overview", "summary of university"], "university_kpi_dashboard", _context_only),
        IntentRule("students_per_dept", ["students per department", "enrollment breakdown", "department strength"], "students_per_department", _context_only),
        IntentRule("academic_report", ["academic performance", "average marks", "performance report"], "academic_performance_report", _context_only),
        IntentRule("placement_report", ["placement performance", "placement report", "placement statistics"], "placement_performance_report", _context_only),
        IntentRule("fee_report", ["fee collection", "revenue report", "fee report"], "fee_collection_report", _context_only),
    ]
