"""
Shared calculator service.

Provides safe arithmetic and academic-calculation helpers (GPA, percentage,
attendance percentage) used by the shared `calculator` tool across all
agents. Uses a restricted eval sandbox — only numbers and basic operators
are permitted. Also understands natural-language arithmetic phrasing (e.g.
"20 times 2", "divide 100 by 4", "10 percent of 500", "square root of 25")
so users don't need to type mathematical operators.
"""
import ast
import logging
import math
import operator
import re

logger = logging.getLogger(__name__)

_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}

_SQRT_RE = re.compile(r"square\s*root\s*of\s*([\d.]+)|sqrt\s*(?:of)?\s*([\d.]+)")
_PERCENT_OF_RE = re.compile(r"([\d.]+)\s*(?:percent|%)\s*of\s*([\d.]+)")
_DIVIDE_BY_RE = re.compile(r"divide\s*([\d.]+)\s*by\s*([\d.]+)")
_DIVIDED_BY_RE = re.compile(r"([\d.]+)\s*divided\s*by\s*([\d.]+)")
_MULTIPLY_RE = re.compile(r"([\d.]+)\s*(?:multiply(?:\s*by)?|multiplied\s*by|times|x)\s*([\d.]+)")
_ADD_RE = re.compile(r"([\d.]+)\s*(?:plus|added\s*to)\s*([\d.]+)")
_SUBTRACT_RE = re.compile(r"([\d.]+)\s*(?:minus|subtract(?:ed)?\s*(?:from|by)?)\s*([\d.]+)")


class CalculatorService:
    def safe_eval(self, expression: str) -> float:
        """Evaluate a basic arithmetic expression safely (no builtins, no names)."""
        try:
            node = ast.parse(expression, mode="eval").body
            return self._eval_node(node)
        except Exception as exc:
            logger.warning("Calculator failed to evaluate %r: %s", expression, exc)
            raise ValueError(f"Invalid expression: {expression}") from exc

    def _eval_node(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](
                self._eval_node(node.left), self._eval_node(node.right)
            )
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](self._eval_node(node.operand))
        raise ValueError("Unsupported expression")

    def parse_natural_language(self, text: str) -> float:
        """
        Parse a natural-language arithmetic request without requiring the
        caller to type mathematical operators. Supports:
            "20 multiply 2" / "20 times 2"   -> 40
            "divide 100 by 4"                -> 25
            "10 percent of 500"              -> 50
            "square root of 25"              -> 5
        Falls back to `safe_eval` on whatever's left if none of the natural
        phrasings match (so plain expressions like "20 * 2" still work).
        """
        lower_text = text.lower().strip()

        match = _SQRT_RE.search(lower_text)
        if match:
            value = float(match.group(1) or match.group(2))
            return round(math.sqrt(value), 4)

        match = _PERCENT_OF_RE.search(lower_text)
        if match:
            pct, base = float(match.group(1)), float(match.group(2))
            return round((pct / 100) * base, 4)

        match = _DIVIDE_BY_RE.search(lower_text)
        if match:
            return round(float(match.group(1)) / float(match.group(2)), 4)

        match = _DIVIDED_BY_RE.search(lower_text)
        if match:
            return round(float(match.group(1)) / float(match.group(2)), 4)

        match = _MULTIPLY_RE.search(lower_text)
        if match:
            return round(float(match.group(1)) * float(match.group(2)), 4)

        match = _ADD_RE.search(lower_text)
        if match:
            return round(float(match.group(1)) + float(match.group(2)), 4)

        match = _SUBTRACT_RE.search(lower_text)
        if match:
            return round(float(match.group(1)) - float(match.group(2)), 4)

        # Fall back to a plain arithmetic expression, stripping common
        # filler words a user might still include (e.g. "what is 20 * 2").
        cleaned = re.sub(r"\b(what\s*is|calculate|equals?|the\s*result\s*of)\b", "", lower_text)
        cleaned = cleaned.replace("x", "*").strip()
        try:
            return self.safe_eval(cleaned)
        except Exception as exc:
            raise ValueError(f"Could not parse a calculation from: {text}") from exc

    def percentage(self, obtained: float, maximum: float) -> float:
        if maximum == 0:
            return 0.0
        return round((obtained / maximum) * 100, 2)

    def gpa_from_marks(self, marks_list: list[float], max_marks: float = 100) -> float:
        """Compute a simple 10-point GPA from a list of percentage-scaled marks."""
        if not marks_list:
            return 0.0
        percentages = [self.percentage(m, max_marks) for m in marks_list]
        avg_pct = sum(percentages) / len(percentages)
        gpa = round(avg_pct / 9.5, 2)  # common Indian university conversion
        return min(gpa, 10.0)

    def attendance_percentage(self, present: int, total: int) -> float:
        return self.percentage(present, total)


calculator_service = CalculatorService()