from __future__ import annotations

from dataclasses import dataclass
import re

from sympy import Add, Abs, Integer, Symbol, Wild, simplify

from core.derivation_engine import DerivationEngine
from core.models import InverseSolveCase, SolveResult
from core.normalizer import to_bracket_notation, to_display_string
from core.parser import n, parse_expression, u, z, delta
from core.partial_fraction import decompose, split_terms
from core.roc_engine import RocEngine
from core.sequence_generator import SequenceGenerator
from core.simplifier import build_alternative_forms, simplify_expression


A = Wild("A", exclude=[z])
C = Wild("C", exclude=[z])
M = Wild("M", exclude=[z])
P = Wild("P", exclude=[z])


@dataclass(slots=True)
class ComponentTerm:
    coefficient: object
    pole: object
    order: int


class InverseZSolver:
    def __init__(
        self,
        derivation_engine: DerivationEngine,
        roc_engine: RocEngine | None = None,
        sequence_generator: SequenceGenerator | None = None,
    ) -> None:
        self.derivation_engine = derivation_engine
        self.roc_engine = roc_engine or RocEngine()
        self.sequence_generator = sequence_generator or SequenceGenerator()

    def solve(self, text: str, roc: str = "", derivation_style: str = "exam_steps") -> SolveResult:
        expr = simplify_expression(parse_expression(text))
        simple_case = self._direct_case(expr, roc)
        if simple_case is not None:
            cases = simple_case
        else:
            cases = self._cases_from_partial_fractions(expr)

        if not cases:
            raise ValueError("Inverse transform support is currently limited to supported rational expressions and standard pairs.")

        chosen = self._choose_case(cases, roc)
        alternatives = [f"{case.roc} -> {to_display_string(simplify(case.time_expression))}" for case in cases]
        display_result = to_display_string(simplify(chosen.time_expression))
        steps = self.derivation_engine.render(
            "inverse_partial_fraction",
            derivation_style,
            {"input_expression": to_display_string(expr), "result_expression": display_result, "roc": chosen.roc},
        )
        poles, zeros = self.roc_engine.poles_and_zeros(expr)
        notes = [chosen.explanation]
        if not roc and len(cases) > 1:
            notes.append("No ROC was supplied, so all mathematically valid inverse cases are shown.")
        try:
            sequence_samples = self.sequence_generator.generate(chosen.time_expression)
        except Exception:
            sequence_samples = []

        return SolveResult(
            mode="inverse",
            input_expression=text,
            normalized_input=to_display_string(expr),
            recognized_signal="Inverse Z-transform",
            result_expression=display_result,
            roc=chosen.roc,
            class_type=chosen.class_type,
            alternative_forms=alternatives,
            steps=steps,
            notes=notes,
            poles=poles,
            zeros=zeros,
            recognized_pattern="Partial fraction inverse",
            sequence_samples=sequence_samples,
            metadata={"cases": [case.to_dict() for case in cases]},
        )

    def _direct_case(self, expr, roc: str) -> list[InverseSolveCase] | None:
        if simplify(expr - 1) == 0:
            return [InverseSolveCase("all z", delta(n), "two-sided", "A constant transform corresponds to the unit sample.")]
        if expr == z**0:
            return [InverseSolveCase("all z", delta(n), "two-sided", "A constant transform corresponds to the unit sample.")]
        if expr.is_Pow and expr.base == z and expr.exp.is_number:
            shift = -expr.exp
            return [InverseSolveCase("z != 0", delta(n - shift), "two-sided", "Power terms in z correspond to shifted impulses.")]
        return None

    def _cases_from_partial_fractions(self, expr) -> list[InverseSolveCase]:
        normalized = decompose(expr / z)
        terms = [self._term_from_fraction(term) for term in split_terms(normalized)]
        if not all(terms):
            return []
        components = [term for term in terms if term is not None]
        poles = [component.pole for component in components]
        unique_poles = []
        for pole in poles:
            if all(simplify(pole - existing) != 0 for existing in unique_poles):
                unique_poles.append(pole)

        if len(unique_poles) == 1:
            pole = unique_poles[0]
            radius = self._radius_display(pole)
            right_expr = simplify(sum(self._component_sequence(component, "right") for component in components))
            left_expr = simplify(sum(self._component_sequence(component, "left") for component in components))
            return [
                InverseSolveCase(f"|z| > {radius}", right_expr, "right-sided", "The ROC outside the pole selects the right-sided sequence."),
                InverseSolveCase(f"|z| < {radius}", left_expr, "left-sided", "The ROC inside the pole selects the left-sided sequence."),
            ]

        numeric_cases = self._numeric_cases(components)
        if numeric_cases:
            return numeric_cases
        return []

    def _numeric_cases(self, components: list[ComponentTerm]) -> list[InverseSolveCase]:
        poles = [component.pole for component in components]
        try:
            ordered = sorted({(float(abs(complex(pole.evalf()))), pole) for pole in poles}, key=lambda item: item[0])
        except Exception:
            return []
        cases: list[InverseSolveCase] = []
        radii = [item[0] for item in ordered]
        for index in range(len(radii) + 1):
            if index == 0:
                roc = f"|z| < {radii[0]:.6g}"
                side_selector = lambda radius: "left"
            elif index == len(radii):
                roc = f"|z| > {radii[-1]:.6g}"
                side_selector = lambda radius: "right"
            else:
                lower = radii[index - 1]
                upper = radii[index]
                roc = f"{lower:.6g} < |z| < {upper:.6g}"
                side_selector = lambda radius, lower=lower: "right" if radius <= lower + 1e-9 else "left"

            expression = 0
            for component in components:
                radius = float(abs(complex(component.pole.evalf())))
                expression += self._component_sequence(component, side_selector(radius))
            class_type = "two-sided" if "|" in roc and "< |z| <" in roc else ("left-sided" if roc.startswith("|z| <") else "right-sided")
            explanation = "ROC placement relative to each pole determines whether each term is right-sided or left-sided."
            cases.append(InverseSolveCase(roc, simplify(expression), class_type, explanation))
        return cases

    def _term_from_fraction(self, term) -> ComponentTerm | None:
        term = simplify(term)
        match = term.match(C / (z - A))
        if match:
            return ComponentTerm(match[C], simplify(match[A]), 1)
        match = term.match(C / (z - A) ** 2)
        if match:
            return ComponentTerm(match[C], simplify(match[A]), 2)
        match = term.match(C / (M * z + P))
        if match and match[M] != 0:
            return ComponentTerm(simplify(match[C] / match[M]), simplify(-match[P] / match[M]), 1)
        match = term.match(C / (M * z + P) ** 2)
        if match and match[M] != 0:
            return ComponentTerm(simplify(match[C] / (match[M] ** 2)), simplify(-match[P] / match[M]), 2)
        return None

    def _component_sequence(self, component: ComponentTerm, side: str):
        coefficient = simplify(component.coefficient)
        pole = simplify(component.pole)
        if component.order == 1:
            base = simplify(coefficient * pole**n)
        else:
            base = simplify((coefficient / pole) * n * pole**n)
        return simplify(base * u(n)) if side == "right" else simplify(-base * u(-n - 1))

    def _choose_case(self, cases: list[InverseSolveCase], roc: str) -> InverseSolveCase:
        if not roc.strip():
            return cases[0]
        normalized = self._normalize_roc_text(roc)
        for case in cases:
            if self._normalize_roc_text(case.roc) == normalized:
                return case
        raise ValueError("The supplied ROC does not match the currently derived inverse cases.")

    def _radius_display(self, pole) -> str:
        text = to_display_string(pole)
        return f"|{text}|"

    def _normalize_roc_text(self, text: str) -> str:
        normalized = text.replace(" ", "")
        normalized = re.sub(r"Abs\(([^()]+)\)", r"|\1|", normalized)
        return normalized
