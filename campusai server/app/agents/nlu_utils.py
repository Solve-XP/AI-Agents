"""
Lightweight NLU helper functions used by each agent's IntentRule
param_builders to pull entities out of free-text messages, falling back
to the caller-supplied `context` dict (e.g. {"student_id": 12}) when
regex extraction doesn't find anything. This keeps the workflow engine
free of any NLP/DB logic while still allowing simple natural-language
requests to resolve to concrete tool parameters.
"""
from __future__ import annotations

import re

ROLL_NUMBER_RE = re.compile(r"\b([A-Za-z]{2,5}\d{3,6})\b")
CODE_RE = re.compile(r"\b([A-Za-z]{2,6}\d{2,6})\b")
INT_RE = re.compile(r"\b(\d+)\b")
ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def extract_roll_number(message: str) -> str | None:
    match = ROLL_NUMBER_RE.search(message)
    return match.group(1) if match else None


def extract_all_codes(message: str) -> list[str]:
    """Return every alphanumeric code-like token in the message (e.g. a
    student roll number AND a subject code appearing in the same sentence),
    in the order they appear. Useful when a single free-text message names
    more than one identifier, e.g. 'enter marks for CSE2201 in CS501'."""
    return CODE_RE.findall(message)


def extract_first_int(message: str) -> int | None:
    match = INT_RE.search(message)
    return int(match.group(1)) if match else None


def extract_iso_date(message: str) -> str | None:
    match = ISO_DATE_RE.search(message)
    return match.group(1) if match else None


def merged(message: str, context: dict, **regex_extractions) -> dict:
    """Merge context values with regex-extracted values, context taking precedence."""
    params = {k: v for k, v in regex_extractions.items() if v is not None}
    params.update({k: v for k, v in context.items() if v is not None})
    return params