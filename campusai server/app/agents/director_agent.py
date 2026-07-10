"""Director Agent — university-wide analytics and executive insights."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.director_prompt import DIRECTOR_AGENT_PROMPT


class DirectorAgent(BaseAgent):
    agent_key = "director"
    display_name = "Director Agent"
    description = "Provides university-wide analytics, KPIs, dashboards, and executive reports."
    system_prompt = DIRECTOR_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "kpi_dashboard",
            ["dashboard", "kpi", "university overview", "summary of university", "key metrics"],
            "university_kpi_dashboard",
            build_params,
        ),
        IntentRule(
            "students_per_dept",
            ["students per department", "enrollment breakdown", "department strength", "student distribution"],
            "students_per_department",
            build_params,
        ),
        IntentRule(
            "academic_report",
            ["academic performance", "average marks", "performance report", "academic report"],
            "academic_performance_report",
            build_params,
        ),
        IntentRule(
            "placement_report",
            ["placement performance", "placement report", "placement statistics", "placement summary"],
            "placement_performance_report",
            build_params,
        ),
        IntentRule(
            "fee_report",
            ["fee collection", "revenue report", "fee report", "collection summary"],
            "fee_collection_report",
            build_params,
        ),
    ]