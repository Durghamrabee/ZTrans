from __future__ import annotations

from sympy import Add, Expr, Poly, apart, fraction

from core.parser import z


def decompose(expr: Expr) -> Expr:
    # Ordinary division handles repeated linear factors efficiently. Only
    # split the remaining irreducible factors over their algebraic roots.
    parts = []
    for term in Add.make_args(apart(expr, z)):
        _, dependent = term.as_independent(z, as_Add=False)
        denominator = fraction(dependent)[1].as_base_exp()[0]
        if Poly(denominator, z).degree() > 1:
            term = apart(term, z, full=True).doit()
        parts.append(term)
    return Add(*parts)


def split_terms(expr: Expr) -> list[Expr]:
    return list(Add.make_args(expr))

