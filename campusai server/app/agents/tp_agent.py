"""Training & Placement Agent — placement management."""
from __future__ import annotations

from app.agents.base_agent import BaseAgent, IntentRule
from app.agents.nlu_utils import merged
from app.agents.prompts.tp_prompt import TP_AGENT_PROMPT


def _context_only(message: str, context: dict) -> dict:
    return merged(message, context)


class TPAgent(BaseAgent):
    agent_key = "tp"
    display_name = "Training & Placement Agent"
    description = "Helps manage companies, placement drives, eligibility, interviews, and placement documents."
    system_prompt = TP_AGENT_PROMPT

    intent_rules = [
        IntentRule("list_companies", ["companies", "which companies", "recruiters"], "list_companies", _context_only),
        IntentRule("create_drive", ["create drive", "new placement drive", "schedule a drive"], "create_placement_drive", _context_only),
        IntentRule("list_drives", ["placement drives", "upcoming drives", "drives list"], "list_placement_drives", _context_only),
        IntentRule("eligibility", ["eligible", "eligibility", "can i apply", "am i eligible"], "check_eligibility", _context_only),
        IntentRule("schedule_interview", ["schedule interview", "book interview", "interview slot"], "schedule_interview", _context_only),
        IntentRule("interview_result", ["interview result", "update result", "selected", "rejected"], "update_interview_result", _context_only),
        IntentRule("documents", ["offer letter", "placement document", "brochure"], "get_placement_documents", _context_only),
    ]
