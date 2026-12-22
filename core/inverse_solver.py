from __future__ import annotations

from dataclasses import dataclass

from sympy import Abs, Expr, Integer, Poly, cancel, diff, factor, factorial, fraction, prod, simplify

from core.derivation_engine import Derivation, DerivationEngine, math_tex, plain
from core.models import InverseSolveCase, SolveResult
from core.normalizer import to_display_string
from core.parser import delta, n, parse_expression, u, z
from core.partial_fraction import decompose, split_terms
from core.roc_engine import Region, RocEngine, exact_coefficients, regions_for_poles, roc_bounds
from core.sequence_generator import SequenceGenerator
from core.simplifier import simplify_expression
from core.validation import check_samples, value_notes, value_theorems


@dataclass(slots=True)
class ComponentTerm:
    coefficient: Expr
    pole: Expr
    order: int


@dataclass(slots=True)
class ResolvedCase:
    case: InverseSolveCase
    region: Region
    terms: list[tuple[ComponentTerm, str, Expr]]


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

    def solve(self, text: str, roc: str = "", derivation_style: str = "exam_steps",
              *, sequence_name: str = "x") -> SolveResult:
        if sequence_name not in {"x", "y", "h"}:
            raise ValueError("Expected x, y or h for the time sequence.")
        trace = self.derivation_engine.start(derivation_style)
        expr = simplify_expression(exact_coefficients(parse_expression(text)))
        transform = f"{sequence_name.upper()}(z)"
        if trace.book:
            trace.equation("Factor the rational transform before taking partial fractions.", transform, factor(expr))
        fractions = decompose(expr / z).doit()
        trace.equation("Divide by z so that each fraction matches an inverse pair after restoring z.",
                       transform + "/z", fractions)
        resolutions = self._cases_from_partial_fractions(fractions, trace)
        cases = [item.case for item in resolutions]
        if not cases:
            raise ValueError("Inverse transform support is currently limited to supported rational expressions and standard pairs.")

        chosen = self._choose_case(cases, roc)
        selected = next(item for item in resolutions if item.case is chosen)
        if trace.enabled:
            if not roc.strip() and len(cases) > 1:
                trace.add("The ROC is unspecified. This derivation uses one possible region. See Alternatives for the others.")
            self._explain_terms(trace, expr, selected)
            trace.equation("Combine the time-domain contributions.", f"{sequence_name}[n]", chosen.time_expression)
        alternatives = [f"{case.roc} -> {to_display_string(simplify(case.time_expression))}" for case in cases]
        display_result = to_display_string(simplify(chosen.time_expression))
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
            steps=trace.text(),
            worked_steps=trace.steps,
            notes=notes,
            poles=poles,
            zeros=zeros,
            recognized_pattern="Partial fraction inverse",
            sequence_samples=sequence_samples,
            verification=check_samples(expr, chosen.roc, sequence_samples),
            metadata={"cases": [case.to_dict() for case in cases], "values": values},
        )

    def _cases_from_partial_fractions(self, fractions: Expr, trace: Derivation) -> list[ResolvedCase]:
        # Decomposing X(z)/z may introduce a 1/z term. It gives delta[n],
        # not a pole of X(z). Higher powers at zero represent actual delays.
        finite = Integer(0)
        components = []
        poles = []
        for term in split_terms(fractions):
            coefficient, power = term.as_coeff_exponent(z)
            if not coefficient.has(z) and power.is_Integer:
                impulse = coefficient * delta(n + power + 1)
                finite += impulse
                trace.pair("Restore z. A monomial selects a single sample.", impulse, term*z)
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
            return [ResolvedCase(case, regions[0], [])]

        # Preserve the right-sided default for a single pole without an explicit ROC.
        if len(set(poles)) == 1:
            regions.reverse()
        cases = []
        for region in regions:
            expression = finite
            terms = []
            for component in components:
                radius = simplify(Abs(component.pole))
                right = region.upper is None or (
                    region.lower is not None and region.lower != 0 and radius <= region.lower
                )
                side = "right" if right else "left"
                contribution = self._component_sequence(component, side)
                expression += contribution
                terms.append((component, side, contribution))
            if region.upper is None:
                class_type = "right-sided"
            elif region.lower is None:
                class_type = "left-sided"
            else:
                class_type = "two-sided"
            case = InverseSolveCase(
                region.text, simplify(expression), class_type,
                "Each pole inside the inner boundary or on it contributes a right-sided term. "
                "Poles on or beyond the outer boundary contribute left-sided terms.",
            )
            cases.append(ResolvedCase(case, region, terms))
        return cases

    def _explain_terms(self, trace: Derivation, expr: Expr, selected: ResolvedCase):
        trace.region("Use this region to choose the side of each pole.", selected.region)
        for index, (term, side, contribution) in enumerate(selected.terms, 1):
            pole, order = term.pole, term.order
            if trace.book:
                multiplicity = max(t.order for t, _, _ in selected.terms if t.pole == pole)
                k = multiplicity - order
                remainder = cancel((z-pole)**multiplicity * expr/z)
                # Taylor coefficients of the regular part give the residues.
                regular = diff(remainder, z, k) / factorial(k)
                reason = (f"Remove the pole at {plain(pole)} of order {multiplicity}. "
                          + (f"Take derivative {k} and divide by {k}! before evaluation."
                             if k else "Evaluate the remaining factor at the pole."))
                trace.add(reason,
                          f"C_{index} = [{plain(regular)}] evaluated at ({plain(pole)}) = {plain(term.coefficient)}",
                          rf"C_{{{index}}}=\left. \left({math_tex(regular)}\right)\right|_{{z={math_tex(pole)}}}"
                          + "=" + math_tex(term.coefficient))
                if order > 1:
                    trace.add(f"The repeated pole contributes a polynomial of degree {order-1}. "
                              "For an inner region take the negative of the sequence on n < 0.",
                              "C*z/(z-a)^m gives C*binomial(n,m-1)*a^(n-m+1) before choosing the side.",
                              r"C\binom{n}{m-1}a^{n-m+1},\quad m=" + str(order))
            comparison = "outside" if side == "right" else "inside"
            trace.pair(f"The ROC lies {comparison} the circle of radius {plain(simplify(Abs(pole)))}. "
                       f"Use the {side}-sided pair for the pole at {plain(pole)}.",
                       contribution, term.coefficient*z/(z-pole)**order)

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
