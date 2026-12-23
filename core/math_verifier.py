"""Conservative checks for plain numeric equalities in generated explanations."""
import ast
import operator
import re
from dataclasses import dataclass

import sympy


@dataclass(frozen=True)
class VerificationIssue:
    line: int
    equation: str


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_NUMERIC_EXPRESSION = re.compile(r"^[\d\s+\-*/().^]+$")


def _numeric_expression(source: str):
    source = source.strip().rstrip(".")
    if not source or len(source) > 120 or not _NUMERIC_EXPRESSION.fullmatch(source):
        return None
    try:
        tree = ast.parse(source.replace("^", "**"), mode="eval")
    except SyntaxError:
        return None

    def convert(node, depth=0):
        if depth > 24:
            raise ValueError("expression is too deep")
        if isinstance(node, ast.Expression):
            return convert(node.body, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return sympy.Rational(str(node.value))
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = convert(node.left, depth + 1)
            right = convert(node.right, depth + 1)
            if isinstance(node.op, ast.Pow):
                if not right.is_Integer or abs(int(right)) > 12:
                    raise ValueError("unsupported exponent")
            return _BINARY_OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _UNARY_OPERATORS[type(node.op)](convert(node.operand, depth + 1))
        raise ValueError("unsupported expression")

    try:
        return convert(tree)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None


def verify_numeric_equalities(text: str) -> list[VerificationIssue]:
    """Check only standalone, numeric equalities; symbolic/LaTeX lines are skipped."""
    issues = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        candidate = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line).strip()
        candidate = candidate.strip("`$ ")
        if candidate.startswith("$$") or candidate.count("=") != 1:
            continue
        left_text, right_text = (part.strip() for part in candidate.split("=", 1))
        left = _numeric_expression(left_text)
        right = _numeric_expression(right_text)
        if left is None or right is None:
            continue
        if sympy.simplify(left - right) != 0:
            issues.append(VerificationIssue(line_number, candidate))
    return issues
