from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from sympy import Abs, Expr, Float, Poly, Rational, cancel, fraction, roots, simplify, solve

from core.normalizer import to_display_string
from core.parser import parse_expression, z


@dataclass(slots=True)
class RocDescription:
    roc: str
    explanation: str
    class_type: str


def exact_coefficients(expr: Expr) -> Expr:
    """Keep decimal coefficients exact before factoring or comparing radii."""
    return expr.xreplace({f: Rational(str(f)) for f in expr.atoms(Float)})


def _bound_key(text: str):
    absolute = text.startswith("|") and text.endswith("|")
    raw = text[1:-1] if absolute else text
    try:
        value = Fraction(raw)
    except (ValueError, ZeroDivisionError):
        return text  # Preserve symbolic bounds such as |a| without evaluating input.
    return abs(value) if absolute else value


def roc_bounds(text: str):
    """Return strict lower/upper bounds. None means that endpoint is absent."""
    text = re.sub(r"\s+", "", text).replace("≠", "!=")
    text = re.sub(r"Abs\(([^()]+)\)", r"|\1|", text)
    if text == "allz":
        return None, None
    if text in {"z!=0", "|z|!=0"}:
        return Fraction(0), None
    if ">" in text and "<" in text:
        raise ValueError("Invalid ROC. Use a consistent inequality direction.")
    if ">" in text:
        text = "<".join(reversed(text.split(">")))
    parts = text.split("<")
    if not all(parts) or parts.count("|z|") != 1:
        raise ValueError("Invalid ROC. Use strict inequalities around |z|.")
    if len(parts) == 2:
        if parts[0] == "|z|":
            return None, _bound_key(parts[1])
        return _bound_key(parts[0]), None
    if len(parts) == 3 and parts[1] == "|z|":
        return _bound_key(parts[0]), _bound_key(parts[2])
    raise ValueError("Invalid ROC. Use strict inequalities around |z|.")


@dataclass(frozen=True)
class Region:
    lower: Expr | None
    upper: Expr | None

    @staticmethod
    def _label(value: Expr) -> str:
        if value.func == Abs:
            return f"|{to_display_string(value.args[0])}|"
        return to_display_string(value)

    @property
    def text(self) -> str:
        if self.lower is None:
            return "all z" if self.upper is None else f"|z| < {self._label(self.upper)}"
        if self.upper is None:
            return f"|z| > {self._label(self.lower)}"
        return f"{self._label(self.lower)} < |z| < {self._label(self.upper)}"


def regions_for_poles(poles: list[Expr]) -> list[Region]:
    """Group equal moduli, preserving distinct nearby radii and excluding |z| < 0."""
    radii = {simplify(Abs(pole)) for pole in poles}
    if not radii:
        return [Region(None, None)]
    nonzero = radii - {0}
    if len(nonzero) > 1 and any(r.free_symbols for r in nonzero):
        raise ValueError("Specify numerical pole values to order symbolic ROC boundaries.")
    ordered = sorted(nonzero)
    if 0 in radii:
        ordered.insert(0, Rational(0))
    regions = [Region(None, ordered[0])] if ordered[0] != 0 else []
    regions.extend(Region(lo, hi) for lo, hi in zip(ordered, ordered[1:]))
    regions.append(Region(ordered[-1], None))
    return regions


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
            inner = Abs(parse_expression(a_value))
            outer = Abs(parse_expression(b_value))
            if (inner - outer).is_nonnegative:
                raise ValueError("Empty ROC: the right-sided radius must be smaller than the left-sided radius.")
            return RocDescription(
                f"|{a_value}| < |z| < |{b_value}|",
                "Two-sided sequences combine outside and inside convergence to form an annulus.",
                "two-sided",
            )
        return RocDescription("unknown", "ROC could not be inferred from the current rule set.", class_type)

    def poles_and_zeros(self, expr: Expr) -> tuple[list[str], list[str]]:
        numerator, denominator = fraction(cancel(exact_coefficients(expr)))
        poles = [to_display_string(pole) for pole in self._solve_polynomial(denominator)]
        zeros = [to_display_string(zero) for zero in self._solve_polynomial(numerator)]
        return poles, zeros

    def possible_inverse_rocs(self, expr: Expr) -> list[str]:
        _, denominator = fraction(cancel(exact_coefficients(expr)))
        poles = self._solve_polynomial(denominator)
        return [region.text for region in regions_for_poles(poles)]

    def _solve_polynomial(self, expr: Expr) -> list[Expr]:
        try:
            poly = Poly(simplify(expr), z)
            if poly.is_zero:
                return []
            found = roots(poly, multiple=True)
            if found:
                return [simplify(value) for value in found]
        except Exception:
            pass
        try:
            return [simplify(value) for value in solve(expr, z)]
        except Exception:
            return []
