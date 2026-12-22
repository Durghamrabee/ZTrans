from __future__ import annotations

import re

from sympy import Expr, factor, simplify, together


def normalize_expression(expr: Expr) -> Expr:
    return simplify(together(expr))


def to_display_string(expr: Expr | str) -> str:
    text = str(expr)
    text = text.replace("**", "^")
    return text


def to_bracket_notation(text: str) -> str:
    text = re.sub(r"\bu\(([^()]*)\)", r"u[\1]", text)
    text = re.sub(r"\bdelta\(([^()]*)\)", r"delta[\1]", text)
    text = re.sub(r"\bx\(([^()]*)\)", r"x[\1]", text)
    text = re.sub(r"\by\(([^()]*)\)", r"y[\1]", text)
    return text.replace("**", "^")


def alternative_forms(expr: Expr) -> list[str]:
    forms: list[str] = []
    candidates = [simplify(expr), together(expr), factor(expr)]
    for candidate in candidates:
        display = to_display_string(candidate)
        if display not in forms:
            forms.append(display)
    return forms

