from __future__ import annotations

from sympy import Add, Expr, apart

from core.parser import z


def decompose(expr: Expr) -> Expr:
    return apart(expr, z, full=True)


def split_terms(expr: Expr) -> list[Expr]:
    return list(Add.make_args(expr))

