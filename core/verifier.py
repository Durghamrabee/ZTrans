from __future__ import annotations

from sympy import N, simplify

from core.models import VerificationResult
from core.parser import parse_expression, z
from core.roc_engine import RocEngine


class VerificationEngine:
    def __init__(self, roc_engine: RocEngine | None = None) -> None:
        self.roc_engine = roc_engine or RocEngine()

    def compare_expressions(self, first: str, second: str) -> VerificationResult:
        expr_a = parse_expression(first)
        expr_b = parse_expression(second)
        symbolic_ok = simplify(expr_a - expr_b) == 0
        sampled_values: list[tuple[str, str]] = []
        numeric_ok = True
        for sample in (1.2, 1.5 + 0.2j, 2.0):
            try:
                value_a = complex(N(expr_a.subs(z, sample)))
                value_b = complex(N(expr_b.subs(z, sample)))
                matched = abs(value_a - value_b) < 1e-7
                numeric_ok = numeric_ok and matched
                sampled_values.append((str(sample), f"{value_a:.6g} vs {value_b:.6g}"))
            except Exception:
                numeric_ok = False
        poles_a, zeros_a = self.roc_engine.poles_and_zeros(expr_a)
        poles_b, zeros_b = self.roc_engine.poles_and_zeros(expr_b)
        poles_zeros_ok = poles_a == poles_b and zeros_a == zeros_b
        summary = "Expressions are equivalent." if symbolic_ok and numeric_ok else "Expressions differ or need closer inspection."
        details = [
            f"Symbolic comparison: {'passed' if symbolic_ok else 'failed'}",
            f"Numeric samples: {'passed' if numeric_ok else 'failed'}",
            f"Pole/zero comparison: {'passed' if poles_zeros_ok else 'failed'}",
        ]
        return VerificationResult(symbolic_ok, numeric_ok, poles_zeros_ok, summary, details, sampled_values)

