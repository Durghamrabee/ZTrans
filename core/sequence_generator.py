from __future__ import annotations

from typing import Iterable

from sympy import Expr, Symbol, pi, simplify

from core.parser import n, parse_expression


DEFAULT_SUBS = {
    Symbol("a"): 0.5,
    Symbol("b"): pi / 4,
}


class SequenceGenerator:
    def generate(self, expr: Expr | str, n_min: int = -5, n_max: int = 10) -> list[tuple[int, complex | float]]:
        parsed = parse_expression(expr) if isinstance(expr, str) else expr
        subs = {symbol: value for symbol, value in DEFAULT_SUBS.items() if symbol in parsed.free_symbols}
        evaluated = simplify(parsed.subs(subs))
        samples: list[tuple[int, complex | float]] = []
        for index in range(n_min, n_max + 1):
            value = complex(evaluated.subs(n, index).evalf())
            if abs(value.imag) < 1e-10:
                samples.append((index, float(value.real)))
            else:
                samples.append((index, value))
        return samples

    def sample_points(self, values: Iterable[tuple[int, complex | float]]) -> tuple[list[int], list[float]]:
        xs: list[int] = []
        ys: list[float] = []
        for index, value in values:
            xs.append(index)
            ys.append(float(value.real if isinstance(value, complex) else value))
        return xs, ys

