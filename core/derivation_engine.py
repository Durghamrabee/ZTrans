"""Build a worked solution from the exact expressions used by each solver."""
from __future__ import annotations

from dataclasses import dataclass

from sympy import Expr, Sum, Symbol, factor, simplify
from sympy.printing.latex import LatexPrinter

from app.config import AppConfig
from core.normalizer import to_bracket_notation, to_display_string
from core.parser import conv, delta, n, parse_expression, u, x, y, z
from core.roc_engine import Region


class _MathPrinter(LatexPrinter):
    def _print_Function(self, expr, exp=None):
        if expr.func in (delta, u, x, y):
            name = r"\delta" if expr.func == delta else expr.func.__name__
            text = name + r"\left[" + self._print(expr.args[0]) + r"\right]"
            return text if exp is None else text + "^{" + exp + "}"
        return super()._print_Function(expr, exp)


def math_tex(expr) -> str:
    return _MathPrinter({"symbol_names": {Symbol("Yz"): "Y(z)"}}).doprint(expr)


def plain(expr) -> str:
    return to_bracket_notation(to_display_string(expr)).replace("Yz", "Y(z)")


@dataclass(frozen=True, slots=True)
class WorkedStep:
    explanation: str
    equation: str = ""
    latex: str = ""

    def text(self) -> str:
        return " ".join(part for part in (self.explanation, self.equation) if part)


class Derivation:
    """A per-solve record. Equations are never reconstructed from prose."""

    def __init__(self, style: str = "exam_steps"):
        if style not in {"result_only", "exam_steps", "book_derivation"}:
            raise ValueError("Unknown derivation style.")
        self.style = style
        self.steps: list[WorkedStep] = []

    @property
    def enabled(self):
        return self.style != "result_only"

    @property
    def book(self):
        return self.style == "book_derivation"

    def add(self, explanation: str, equation: str = "", latex: str = ""):
        if self.enabled:
            self.steps.append(WorkedStep(explanation, equation, latex))

    def equation(self, explanation: str, *terms):
        """Use strings only for fixed mathematical labels and SymPy for values."""
        if not self.enabled:
            return
        self.add(explanation, " = ".join(plain(t) for t in terms),
                 " = ".join(t if isinstance(t, str) else math_tex(t) for t in terms))

    def pair(self, explanation: str, sequence: Expr, spectrum: Expr):
        if self.enabled:
            self.add(explanation, f"{plain(sequence)} <-> {plain(spectrum)}",
                     math_tex(sequence) + r"\quad\longleftrightarrow\quad " + math_tex(spectrum))

    def region(self, explanation: str, region: Region):
        if not self.enabled:
            return
        lo, hi = region.lower, region.upper
        if lo is None and hi is None:
            self.add(explanation, "all z", r"z\in\mathbb{C}")
            return
        if hi is None:
            formula = r"|z| > " + math_tex(lo)
        else:
            formula = (math_tex(lo) + " < " if lo is not None else "") + "|z| < " + math_tex(hi)
        self.add(explanation, region.text, formula)

    def finish_forward(self, result: Expr, region: Region):
        if not self.enabled:
            return
        reduced = factor(result)
        if self.book and reduced != result:
            self.equation("Factor the reduced expression to expose any remaining poles.", "X(z)", reduced)
        self.equation("Write the simplified transform.", "X(z)", result)
        self.region("Use the convergence region of the surviving terms.", region)

    def values(self, result: Expr, values: dict):
        if not self.book:
            return
        if values["initial"] is None:
            self.add(values["reason"])
            return
        initial = values["initial"]
        self.add("The sequence is causal. Take the limit at infinity to recover the first sample.",
                 f"x[0] = lim z->infinity X(z) = {initial}",
                 r"x[0]=\lim_{z\to\infty}X(z)=" + math_tex(parse_expression(initial)))
        residual = factor((z-1)*result/z)
        self.equation("Check the remaining poles before applying the final value theorem.",
                      "(1-1/z)X(z)", residual)
        if values["final"] is None:
            self.add(values["reason"])
        else:
            self.add("All remaining poles lie strictly inside the unit circle. Evaluate at z = 1.",
                     "lim n->infinity x[n] = " + values["final"],
                     r"\lim_{n\to\infty}x[n]=" + math_tex(simplify(residual.subs(z, 1))))

    def text(self) -> list[str]:
        return [step.text() for step in self.steps]


class DerivationEngine:
    """Keep the shared service stateless across separate solves and nested inversions."""

    def __init__(self, config: AppConfig):
        self.config = config

    def start(self, style: str) -> Derivation:
        return Derivation(style)

    def render(self, template_id: str, style: str, context: dict[str, str] | None = None) -> list[str]:
        """Legacy catalog API. Live solvers record their own expressions instead."""
        from utils.file_io import read_json_file
        templates = read_json_file(self.config.data_dir / "derivation_templates.json", default={})
        entry = templates.get(template_id, {})
        rendered = []
        for line in entry.get(style, entry.get("exam_steps", [])):
            try:
                rendered.append(line.format(**(context or {})))
            except (KeyError, IndexError, ValueError):
                rendered.append(line)
        return rendered


def convolution_by_summation(trace: Derivation, signal: Expr) -> None:
    """A second derivation for two causal, unit-amplitude exponentials."""
    if not trace.book or signal.func != conv:
        return
    a, b = (term.subs(n, 1) for term in signal.args)
    if any(base == 0 or simplify(term - base**n*u(n)) != 0
           for base, term in zip((a, b), signal.args)):
        return
    k = Symbol("k", integer=True)
    trace.equation("Second method. Both steps are active only for 0 <= k <= n. For n < 0 the output is zero.",
                   "y[n]", Sum(a**k * b**(n-k), (k, 0, n)))
    if simplify(a-b) == 0:
        trace.equation("For n >= 0, each of the n+1 terms has the same value.",
                       "y[n]", (n+1)*a**n*u(n))
    elif (a-b).is_zero is False:
        trace.equation("Sum the finite geometric progression and restore the unit step.",
                       "y[n]", (a**(n+1)-b**(n+1))/(a-b)*u(n))
    else:
        trace.add("Use the equal-base formula if the bases coincide.")
