from __future__ import annotations

from sympy import Expr, cancel, factor, simplify, together

from core.normalizer import alternative_forms, to_display_string


def simplify_expression(expr: Expr) -> Expr:
    return simplify(cancel(together(expr)))


def build_alternative_forms(expr: Expr) -> list[str]:
    return alternative_forms(expr)


def preferred_display(expr: Expr) -> str:
    return to_display_string(factor(simplify_expression(expr)))

