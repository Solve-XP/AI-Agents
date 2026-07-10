"""
Lightweight NLU helper functions shared by every agent's IntentRule
param_builders and by the workflow engine's multi-turn slot-filling logic.

This module intentionally stays free of any DB/network access — it only
does regex/string-based entity extraction from free text, falling back to
the caller-supplied `context` dict when regex extraction doesn't find
anything. Numeric/friendly identifiers extracted here (roll_number,
subject_code, employee_code, company_name, department_code) are resolved
to real database IDs later, in the workflow engine, via repository lookups.
"""
from __future__ import annotations

import datetime as dt
import re

ROLL_NUMBER_RE = re.compile(r"\b([A-Za-z]{2,5}\d{3,6})\b")
CODE_RE = re.compile(r"\b([A-Za-z]{2,6}\d{2,6})\b")
EMPLOYEE_CODE_RE = re.compile(r"\b([A-Za-z]+-[A-Za-z0-9]+-\d+)\b")
INT_RE = re.compile(r"\b(\d+)\b")
NUMBER_RE = re.compile(r"[-+]?\d*\.?\d+")
ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
ACADEMIC_YEAR_RE = re.compile(r"\b(20\d{2}-\d{2,4})\b")

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

DEPARTMENT_ALIASES = {
    "computer science & engineering": "CSE",
    "computer science and engineering": "CSE",
    "computer science": "CSE",
    "cse": "CSE",
    "electronics & communication": "ECE",
    "electronics and communication": "ECE",
    "electronics": "ECE",
    "ece": "ECE",
    "mechanical engineering": "MECH",
    "mechanical": "MECH",
    "mech": "MECH",
}

CALC_KEYWORDS = [
    "multiply", "multiplied", "times", "divide", "divided", "plus", "minus",
    "subtract", "subtracted", "percent", "%", "square root", "sqrt",
    "calculate", "sum of", "product of", "added to",
]

# Company-name patterns applied to the ORIGINAL (non-lowercased) message so
# capitalization can be used as a signal, e.g. "Schedule Infosys interview
# next Monday" -> "Infosys".
_LEADING_COMMAND_WORDS_RE = re.compile(
    r"^(schedule|book|arrange|organize|set\s*up|create|add|please)\s+", re.IGNORECASE
)
_COMPANY_PATTERNS = [
    re.compile(r"\b([A-Z][\w&.\-]*(?:\s+[A-Z][\w&.\-]*)*)\s+interview\b"),
    re.compile(r"\binterview\s+with\s+([A-Z][\w&.\-]*(?:\s+[A-Z][\w&.\-]*)*)"),
    re.compile(r"\b([A-Z][\w&.\-]*(?:\s+[A-Z][\w&.\-]*)*)\s+drive\b"),
    re.compile(r"\bdrive\s+(?:for|with)\s+([A-Z][\w&.\-]*(?:\s+[A-Z][\w&.\-]*)*)"),
]

_MARKS_PATTERNS = [
    re.compile(r"(\d+(?:\.\d+)?)\s*marks\b"),
    re.compile(r"marks?\s*(?:obtained|scored|is|:)?\s*(\d+(?:\.\d+)?)"),
    re.compile(r"\bscored\s*(\d+(?:\.\d+)?)"),
    re.compile(r"\bgot\s*(\d+(?:\.\d+)?)"),
]


def extract_roll_number(message: str) -> str | None:
    match = ROLL_NUMBER_RE.search(message)
    return match.group(1) if match else None


def extract_all_codes(message: str) -> list[str]:
    """Return every alphanumeric code-like token in the message (e.g. a
    student roll number AND a subject code appearing in the same sentence),
    in the order they appear. Useful when a single free-text message names
    more than one identifier, e.g. 'enter marks for CSE2201 in CS501'."""
    return CODE_RE.findall(message)


def extract_employee_code(message: str) -> str | None:
    match = EMPLOYEE_CODE_RE.search(message)
    return match.group(1) if match else None


def extract_company_name(message: str) -> str | None:
    cleaned = _LEADING_COMMAND_WORDS_RE.sub("", message.strip())
    for pattern in _COMPANY_PATTERNS:
        match = pattern.search(cleaned)
        if match:
            return match.group(1).strip()
    return None


def extract_exam_type(lower_message: str) -> str | None:
    match = re.search(r"internal\s*(?:exam\s*)?([12])\b", lower_message)
    if match:
        return f"internal{match.group(1)}"
    if re.search(r"mid[\s-]?term", lower_message):
        return "midterm"
    if re.search(r"\bfinal(?:\s*exam)?\b", lower_message):
        return "final"
    return None


def extract_marks(lower_message: str) -> float | None:
    for pattern in _MARKS_PATTERNS:
        match = pattern.search(lower_message)
        if match:
            return float(match.group(1))
    return None


def extract_attendance_status(lower_message: str) -> str | None:
    if re.search(r"\babsent\b", lower_message):
        return "absent"
    if re.search(r"\bpresent\b", lower_message):
        return "present"
    return None


def extract_semester(lower_message: str) -> int | None:
    match = re.search(r"sem(?:ester)?\s*(\d{1,2})\b", lower_message)
    return int(match.group(1)) if match else None


def extract_academic_year(message: str) -> str | None:
    match = ACADEMIC_YEAR_RE.search(message)
    return match.group(1) if match else None


def extract_department_code(lower_message: str) -> str | None:
    for alias, code in DEPARTMENT_ALIASES.items():
        if alias in lower_message:
            return code
    return None


def extract_first_int(message: str) -> int | None:
    match = INT_RE.search(message)
    return int(match.group(1)) if match else None


def extract_iso_date(message: str) -> str | None:
    match = ISO_DATE_RE.search(message)
    return match.group(1) if match else None


def extract_natural_date(message: str) -> str | None:
    """Resolve an ISO date, or a relative/natural date reference such as
    'today', 'tomorrow', 'next Monday', or 'in 3 days', to an ISO date
    string. Returns None if no date reference is recognized."""
    iso = extract_iso_date(message)
    if iso:
        return iso

    lower_message = message.lower()
    today = dt.date.today()

    if "day after tomorrow" in lower_message:
        return (today + dt.timedelta(days=2)).isoformat()
    if "tomorrow" in lower_message:
        return (today + dt.timedelta(days=1)).isoformat()
    if "yesterday" in lower_message:
        return (today - dt.timedelta(days=1)).isoformat()
    if "today" in lower_message:
        return today.isoformat()

    match = re.search(r"next\s+(" + "|".join(WEEKDAYS) + r")", lower_message)
    if match:
        target = WEEKDAYS.index(match.group(1))
        days_ahead = (target - today.weekday() + 7) % 7
        days_ahead = days_ahead if days_ahead != 0 else 7
        return (today + dt.timedelta(days=days_ahead)).isoformat()

    match = re.search(r"this\s+(" + "|".join(WEEKDAYS) + r")", lower_message)
    if match:
        target = WEEKDAYS.index(match.group(1))
        days_ahead = (target - today.weekday()) % 7
        return (today + dt.timedelta(days=days_ahead)).isoformat()

    match = re.search(r"in\s+(\d+)\s+days?", lower_message)
    if match:
        return (today + dt.timedelta(days=int(match.group(1)))).isoformat()

    return None


def extract_scheduled_at(message: str) -> str | None:
    """Resolve a date reference to an ISO datetime, defaulting to 10:00 AM
    when only a date (no time-of-day) is mentioned."""
    date_value = extract_natural_date(message)
    return f"{date_value}T10:00:00" if date_value else None


def looks_like_calculation(lower_message: str) -> bool:
    """True if the message reads like a natural-language arithmetic request
    (e.g. '20 times 2', 'divide 100 by 4', '10 percent of 500',
    'square root of 25')."""
    if not any(char.isdigit() for char in lower_message):
        return False
    return any(keyword in lower_message for keyword in CALC_KEYWORDS)


def phrase_matches(phrase: str, lower_message: str) -> bool:
    """
    Match an intent-trigger phrase against a message.

    Single-word phrases use a simple substring check (so "policy" also
    matches "policies"). Multi-word phrases require every word to appear
    SOMEWHERE in the message, not necessarily contiguously — this is what
    lets "enter marks" match "enter 82 marks for CSE2201" and "schedule
    interview" match "Schedule Infosys interview next Monday", where a
    student/subject/company name is inserted between the trigger words.
    """
    words = phrase.split()
    if len(words) == 1:
        return phrase in lower_message
    return all(word in lower_message for word in words)


def merged(message: str, context: dict, **regex_extractions) -> dict:
    """Merge context values with regex-extracted values, context taking precedence."""
    params = {k: v for k, v in regex_extractions.items() if v is not None}
    params.update({k: v for k, v in context.items() if v is not None})
    return params


def build_params(message: str, context: dict) -> dict:
    """
    Generic, best-effort parameter extraction shared by every agent's
    IntentRule param_builder. Pulls every entity type it can recognize out
    of the free-text message (roll number, subject code, employee code,
    company name, exam type, marks, attendance status, dates, semester,
    academic year, department code), then lets any explicit `context` value
    (supplied by the caller/frontend) override the guess — context is
    always the source of truth when present.
    """
    lower_message = message.lower()
    extracted: dict = {}

    codes = extract_all_codes(message)
    if len(codes) >= 1:
        extracted["roll_number"] = codes[0]
    if len(codes) >= 2:
        extracted["subject_code"] = codes[1]

    company = extract_company_name(message)
    if company:
        extracted["company_name"] = company

    employee_code = extract_employee_code(message)
    if employee_code:
        extracted["employee_code"] = employee_code

    exam_type = extract_exam_type(lower_message)
    if exam_type:
        extracted["exam_type"] = exam_type

    marks = extract_marks(lower_message)
    if marks is not None:
        extracted["marks_obtained"] = marks

    status = extract_attendance_status(lower_message)
    if status:
        extracted["status"] = status

    date_value = extract_natural_date(message)
    if date_value:
        extracted["date"] = date_value
        extracted["due_date"] = date_value
        extracted["drive_date"] = date_value
        extracted["start_date"] = date_value
        extracted["registration_deadline"] = date_value
        extracted["scheduled_at"] = f"{date_value}T10:00:00"

    semester = extract_semester(lower_message)
    if semester is not None:
        extracted["semester"] = semester
        extracted["min_semester"] = semester

    academic_year = extract_academic_year(message)
    if academic_year:
        extracted["academic_year"] = academic_year

    dept_code = extract_department_code(lower_message)
    if dept_code:
        extracted["department_code"] = dept_code

    return merged(message, context, **extracted)


# Fields whose *_id form should be resolved through a "friendly identifier"
# lookup rather than being asked for directly (used by the workflow engine's
# entity-resolution step and by extract_single_field below).
ID_TO_FRIENDLY_KEY = {
    "student_id": "roll_number",
    "subject_id": "subject_code",
    "faculty_id": "employee_code",
    "company_id": "company_name",
    "department_id": "department_code",
}

_RAW_ID_FIELDS = set(ID_TO_FRIENDLY_KEY)
_NUMERIC_FIELDS = {
    "marks_obtained", "max_marks", "package_lpa", "tuition_fee", "exam_fee",
    "hostel_fee", "library_fee", "total_fee", "min_cgpa", "credits",
    "period_number", "max_backlogs",
}
_DATE_FIELDS = {"date", "due_date", "drive_date", "start_date", "end_date", "registration_deadline"}


def extract_single_field(field: str, message: str):
    """
    Targeted, single-field extraction used during multi-turn slot-filling:
    the workflow engine already knows exactly which field it's waiting for
    (e.g. "subject_id" after asking "which subject is this for?"), so rather
    than guessing across the whole message it asks specifically for that one
    value. Falls back to treating the raw message as the answer for
    free-text fields (title, description, body, etc.).
    """
    text = message.strip()
    lower_message = message.lower()

    if field in _RAW_ID_FIELDS and text.isdigit():
        return int(text)

    if field in ("roll_number", "student_id"):
        codes = extract_all_codes(message)
        return codes[0] if codes else extract_roll_number(message)
    if field in ("subject_code", "subject_id"):
        codes = extract_all_codes(message)
        return codes[0] if codes else None
    if field in ("employee_code", "faculty_id"):
        return extract_employee_code(message)
    if field in ("company_name", "company_id"):
        return extract_company_name(message) or (text or None)
    if field == "exam_type":
        return extract_exam_type(lower_message)
    if field in _NUMERIC_FIELDS:
        match = NUMBER_RE.search(message)
        return float(match.group()) if match else None
    if field == "status":
        return extract_attendance_status(lower_message)
    if field in _DATE_FIELDS:
        return extract_natural_date(message)
    if field == "scheduled_at":
        return extract_scheduled_at(message)
    if field in ("semester", "min_semester"):
        return extract_semester(lower_message)
    if field == "academic_year":
        return extract_academic_year(message)
    if field in ("department_code", "department_id"):
        return extract_department_code(lower_message)

    # Free-text field (title, description, body, file_path, name, email,
    # round_name, result, room, day_of_week, start_time, end_time, etc.):
    # the user is directly answering our question, so use their message.
    return text or None