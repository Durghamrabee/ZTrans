from __future__ import annotations

from dataclasses import dataclass

from sympy import Abs, Expr, Integer, Poly, factorial, fraction, prod, simplify

from core.derivation_engine import DerivationEngine
from core.models import InverseSolveCase, SolveResult
from core.normalizer import to_display_string
from core.parser import delta, n, parse_expression, u, z
from core.partial_fraction import decompose, split_terms
from core.roc_engine import RocEngine, exact_coefficients, regions_for_poles, roc_bounds
from core.sequence_generator import SequenceGenerator
from core.simplifier import simplify_expression
from core.validation import check_samples, value_notes, value_theorems


@dataclass(slots=True)
class ComponentTerm:
    coefficient: Expr
    pole: Expr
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
        expr = simplify_expression(exact_coefficients(parse_expression(text)))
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

        values = value_theorems(expr, chosen.roc)
        notes.extend(value_notes(values))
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
            verification=check_samples(expr, chosen.roc, sequence_samples),
            metadata={"cases": [case.to_dict() for case in cases], "values": values},
        )

    def _cases_from_partial_fractions(self, expr: Expr) -> list[InverseSolveCase]:
        # Decomposing X(z)/z may introduce a 1/z term. It gives delta[n],
        # not a pole of X(z). Higher powers at zero represent actual delays.
        finite = Integer(0)
        components = []
        poles = []
        for term in split_terms(decompose(expr / z).doit()):
            coefficient, power = term.as_coeff_exponent(z)
            if not coefficient.has(z) and power.is_Integer:
                finite += coefficient * delta(n + power + 1)
                if power < -1:
                    poles.append(Integer(0))
                continue
            component = self._term_from_fraction(term)
            if component is None:
                return []
            components.append(component)
            poles.append(component.pole)

        regions = regions_for_poles(poles)
        if not components:
            case = InverseSolveCase(
                regions[0].text, finite, "two-sided",
                "Each Laurent monomial corresponds to a shifted impulse.",
            )
            return [case]

        # Preserve the right-sided default for a single pole without an explicit ROC.
        if len(set(poles)) == 1:
            regions.reverse()
        cases = []
        for region in regions:
            expression = finite
            for component in components:
                radius = simplify(Abs(component.pole))
                right = region.upper is None or (
                    region.lower is not None and region.lower != 0 and radius <= region.lower
                )
                expression += self._component_sequence(component, "right" if right else "left")
            if region.upper is None:
                class_type = "right-sided"
            elif region.lower is None:
                class_type = "left-sided"
            else:
                class_type = "two-sided"
            cases.append(InverseSolveCase(
                region.text, simplify(expression), class_type,
                "Each pole inside the inner boundary or on it contributes a right-sided term. "
                "Poles on or beyond the outer boundary contribute left-sided terms.",
            ))
        return cases

    def _term_from_fraction(self, term: Expr) -> ComponentTerm | None:
        scale, dependent = term.as_independent(z, as_Add=False)
        numerator, denominator = fraction(dependent)
        factor, order = denominator.as_base_exp()
        if not order.is_Integer or order < 1 or numerator.has(z) or not factor.is_polynomial(z):
            return None
        linear = Poly(factor, z)
        if linear.degree() != 1:
            return None
        slope = linear.LC()
        return ComponentTerm(simplify(scale * numerator / slope**order), simplify(-linear.TC() / slope), int(order))

    def _component_sequence(self, component: ComponentTerm, side: str):
        coefficient = simplify(component.coefficient)
        pole = simplify(component.pole)
        # For C*z/(z-a)^m, the falling factorial also gives the correct
        # negative-index binomial coefficients for the inner ROC.
        k = component.order - 1
        choose = prod(n - j for j in range(k)) / factorial(k)
        base = coefficient * choose * pole**(n-k)
        return simplify(base * u(n)) if side == "right" else simplify(-base * u(-n - 1))

    def _choose_case(self, cases: list[InverseSolveCase], roc: str) -> InverseSolveCase:
        if not roc.strip():
            return cases[0]
        normalized = roc_bounds(roc)
        for case in cases:
            if roc_bounds(case.roc) == normalized:
                return case
        raise ValueError("The supplied ROC does not match the currently derived inverse cases.")
