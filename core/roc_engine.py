from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sympy import Abs, Expr, Poly, fraction, roots, simplify, solve, together

from core.normalizer import to_display_string
from core.parser import parse_expression, z


@dataclass(slots=True)
class RocDescription:
    roc: str
    explanation: str
    class_type: str


class RocEngine:
    def describe(self, family: str, parameters: dict[str, str], class_type: str) -> RocDescription:
        if family == "delta_basic":
            return RocDescription("all z", "Finite-length sequences converge for the full z-plane.", "two-sided")
        if family == "delta_shifted":
            return RocDescription("z != 0", "Shifted impulses create a power of z^{-1}, excluding the origin.", "two-sided")
        if family in {"unit_step", "n_unit_step"}:
            return RocDescription("|z| > 1", "A right-sided geometric-series family converges outside the pole.", "right-sided")
        if family in {"unit_step_left"}:
            return RocDescription("|z| < 1", "A left-sided geometric-series family converges inside the pole.", "left-sided")
        if family in {"exp_right", "n_exp_right", "exp_sin_right", "exp_cos_right"}:
            a_value = parameters.get("a", "a")
            return RocDescription(f"|z| > |{a_value}|", "A right-sided exponential family converges outside the pole radius.", "right-sided")
        if family in {"exp_left", "n_exp_left"}:
            a_value = parameters.get("a", "a")
            return RocDescription(f"|z| < |{a_value}|", "A left-sided exponential family converges inside the pole radius.", "left-sided")
        if family == "two_sided_annulus":
            a_value = parameters.get("a", "a")
            b_value = parameters.get("b", "b")
            return RocDescription(
                f"|{a_value}| < |z| < |{b_value}|",
                "Two-sided sequences combine outside and inside convergence to form an annulus.",
                "two-sided",
            )
        return RocDescription("unknown", "ROC could not be inferred from the current rule set.", class_type)

    def poles_and_zeros(self, expr: Expr) -> tuple[list[str], list[str]]:
        numerator, denominator = fraction(together(expr))
        poles = self._solve_polynomial(denominator)
        zeros = self._solve_polynomial(numerator)
        return poles, zeros

    def possible_inverse_rocs(self, expr: Expr) -> list[str]:
        poles, _ = self.poles_and_zeros(expr)
        if not poles:
            return ["all z"]
        if len(poles) == 1:
            radius = self._radius_label(poles[0])
            return [f"|z| < {radius}", f"|z| > {radius}"]
        numeric_radii = self._sorted_numeric_radii(poles)
        if numeric_radii:
            regions = [f"|z| < {numeric_radii[0]:.6g}"]
            for lower, upper in zip(numeric_radii, numeric_radii[1:]):
                regions.append(f"{lower:.6g} < |z| < {upper:.6g}")
            regions.append(f"|z| > {numeric_radii[-1]:.6g}")
            return regions
        return [f"|z| > {self._radius_label(poles[0])}", f"|z| < {self._radius_label(poles[0])}"]

    def _solve_polynomial(self, expr: Expr) -> list[str]:
        try:
            poly = Poly(simplify(expr), z)
            if poly.is_zero:
                return []
            found = roots(poly, multiple=True)
            if found:
                return [to_display_string(simplify(value)) for value in found]
        except Exception:
            pass
        try:
            return [to_display_string(simplify(value)) for value in solve(expr, z)]
        except Exception:
            return []

    def _sorted_numeric_radii(self, pole_strings: list[str]) -> list[float]:
        radii: list[float] = []
        for pole_text in pole_strings:
            try:
                pole_value = complex(parse_expression(pole_text).evalf())
                radii.append(abs(pole_value))
            except Exception:
                return []
        return sorted(set(radii))

    def _radius_label(self, pole_text: str) -> str:
        try:
            pole_expr = simplify(pole_text)
            return to_display_string(Abs(pole_expr))
        except Exception:
            return f"|{pole_text}|"
