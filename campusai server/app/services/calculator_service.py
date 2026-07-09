"""
Shared calculator service.

Provides safe arithmetic and academic-calculation helpers (GPA, percentage,
attendance percentage) used by the shared `calculator` tool across all
agents. Uses a restricted eval sandbox — only numbers and basic operators
are permitted.
"""
import ast
import logging
import operator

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
