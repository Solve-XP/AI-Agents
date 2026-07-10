"""Training & Placement Agent — placement management."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import build_params
from app.agents.prompts.tp_prompt import TP_AGENT_PROMPT


class TPAgent(BaseAgent):
    agent_key = "tp"
    display_name = "Training & Placement Agent"
    description = "Helps manage companies, placement drives, eligibility, interviews, and placement documents."
    system_prompt = TP_AGENT_PROMPT

    intent_rules = [
        IntentRule(
            "list_companies",
            ["companies", "which companies", "recruiters", "company list", "registered companies"],
            "list_companies",
            build_params,
        ),
        IntentRule(
            "create_drive",
            ["create drive", "new placement drive", "schedule a drive", "add drive", "organize drive"],
            "create_placement_drive",
            build_params,
        ),
        IntentRule(
            "list_drives",
            ["placement drives", "upcoming drives", "drives list", "scheduled drives", "drive schedule"],
            "list_placement_drives",
            build_params,
        ),
        IntentRule(
            "eligibility",
            ["eligible", "eligibility", "can i apply", "am i eligible", "eligibility criteria"],
            "check_eligibility",
            build_params,
        ),
        IntentRule(
            "schedule_interview",
            ["schedule interview", "book interview", "interview slot", "arrange interview", "set up interview", "interview for", "book an interview"],
            "schedule_interview",
            build_params,
        ),
        IntentRule(
            "interview_result",
            ["interview result", "update result", "interview outcome", "result update"],
            "update_interview_result",
            build_params,
        ),
        IntentRule(
            "documents",
            ["offer letter", "placement document", "brochure", "company brochure"],
            "get_placement_documents",
            build_params,
        ),
    ]