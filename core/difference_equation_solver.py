from __future__ import annotations

from sympy import Add, Symbol, factor, simplify, solve
from sympy.core.function import AppliedUndef

from core.derivation_engine import DerivationEngine
from core.inverse_solver import InverseZSolver
from core.models import DifferenceEquationResult
from core.normalizer import to_display_string
from core.parser import n, parse_equation, parse_expression, x, y, z
from core.properties import expand_motion
from core.roc_engine import exact_coefficients
from core.sequence_generator import SequenceGenerator


Yz = Symbol("Yz")


class DifferenceEquationSolver:
    def __init__(
        self,
        forward_solver,
        inverse_solver: InverseZSolver,
        derivation_engine: DerivationEngine,
        sequence_generator: SequenceGenerator | None = None,
    ) -> None:
        self.forward_solver = forward_solver
        self.inverse_solver = inverse_solver
        self.derivation_engine = derivation_engine
        self.sequence_generator = sequence_generator or SequenceGenerator()

    def solve(
        self,
        equation_text: str,
        input_expression: str,
        initial_conditions: dict[str, str] | None = None,
        derivation_style: str = "exam_steps",
    ) -> DifferenceEquationResult:
        initial_conditions = initial_conditions or {}
        trace = self.derivation_engine.start(derivation_style)
        parsed = parse_equation(equation_text)
        parsed.left = exact_coefficients(parsed.left)
        parsed.right = exact_coefficients(parsed.right)
        forward_result = self.forward_solver.solve(input_expression, derivation_style="result_only")
        x_of_z = parse_expression(forward_result.result_expression)
        if forward_result.metadata["values"]["initial"] is None:
            raise ValueError("This unilateral solver requires a causal input. Remove negative-time samples.")
        input_expr = expand_motion(parse_expression(forward_result.metadata.get("time_expression", input_expression)))

        if trace.book:
            trace.equation("Apply the unilateral transform from n = 0, keeping the output history.",
                           parsed.left, parsed.right)
        trace.pair("Transform the causal input.", input_expr, x_of_z)
        if trace.enabled:
            delayed = sorted((parsed.left - parsed.right).atoms(AppliedUndef), key=str)
            for call in delayed:
                lag = simplify(n-call.args[0])
                if not lag.is_Integer or lag <= 0:
                    continue
                if call.func == y:
                    if trace.book:
                        trace.add("A delay moves output samples from negative time into the unilateral sum.",
                                  "y[n-k] <-> z^(-k)Y(z) + sum y[-j] z^(j-k)",
                                  r"y[n-k]\quad\longleftrightarrow\quad z^{-k}Y(z)+\sum_{j=1}^k y[-j]z^{j-k}")
                    history = ", ".join(f"y[-{i}] = " + initial_conditions.get(f"y[-{i}]", "0")
                                        for i in range(1, int(lag)+1))
                    trace.pair(f"Substitute the output history {history}.", call,
                               self._unilateral_output_shift(int(lag), initial_conditions))
                elif call.func == x:
                    trace.pair("The delayed input has zero prehistory.", call, z**(-lag)*x_of_z)

        lhs_transformed = self._transform_side(parsed.left, x_of_z, input_expr, initial_conditions)
        rhs_transformed = self._transform_side(parsed.right, x_of_z, input_expr, initial_conditions)
        residual = exact_coefficients(lhs_transformed - rhs_transformed)
        trace.equation("Substitute the transformed terms.", lhs_transformed, rhs_transformed)
        if trace.book:
            trace.equation("Collect all terms containing Y(z) on the left.",
                           factor(residual.diff(Yz))*Yz, factor(-residual.subs(Yz, 0)))
        solved = solve(residual, Yz)
        if not solved:
            raise ValueError("Unable to isolate Y(z) from the transformed equation.")
        y_of_z = simplify(solved[0])

        # The unilateral output is right-sided. Use the exact outer region,
        # including the origin-only and pole-free cases, without rounding.
        roc = self.inverse_solver.roc_engine.possible_inverse_rocs(y_of_z)[-1]
        trace.equation("Divide by the coefficient of Y(z) and simplify.", "Y(z)", y_of_z)
        trace.add("Choose the outer ROC for the unilateral output. " + roc)
        inverse = self.inverse_solver.solve(to_display_string(y_of_z), roc=roc,
                                            derivation_style=derivation_style, sequence_name="y")
        output_expression = inverse.result_expression
        sequence_samples = inverse.sequence_samples

        trace.steps.extend(inverse.worked_steps)
        if trace.book:
            direct = (parsed.left-parsed.right).subs(n, 0)
            for call in direct.atoms(AppliedUndef):
                k = int(call.args[0])
                if call.func == x:
                    direct = direct.subs(call, input_expr.subs(n, k))
                elif k < 0:
                    direct = direct.subs(call, parse_expression(initial_conditions.get(f"y[{k}]", "0")))
            first = solve(exact_coefficients(direct), y(0))
            if first:
                trace.equation("Check the first sample directly in the original recurrence.", y(0), first[0])
        notes = ["Uses the unilateral Z-transform for the output sequence and applies provided initial conditions."]

        verification = self._check_equation(
            parsed.left - parsed.right, input_expr, parse_expression(output_expression), initial_conditions
        )
        return DifferenceEquationResult(
            equation=equation_text,
            input_expression=input_expression,
            transformed_equation=f"{to_display_string(lhs_transformed)} = {to_display_string(rhs_transformed)}",
            y_of_z=to_display_string(y_of_z),
            output_expression=output_expression,
            roc=roc,
            steps=trace.text(),
            worked_steps=trace.steps,
            notes=notes,
            sequence_samples=sequence_samples,
            verification=verification,
        )

    @staticmethod
    def _check_equation(residual, source, output, initial):
        """Substitute into the original recurrence, independently of the Z-domain steps."""
        checks = []
        for k in range(11):
            equation = residual.subs(n, k)
            substitutions = {}
            for call in equation.atoms(AppliedUndef):
                index = int(call.args[0])
                if call.func == x:
                    substitutions[call] = source.subs(n, index)
                elif index < 0:
                    substitutions[call] = parse_expression(initial.get(f"y[{index}]", "0"))
                else:
                    substitutions[call] = output.subs(n, index)
            error = simplify(exact_coefficients(equation.xreplace(substitutions)))
            if error.is_zero is False:
                return {"status": "failed", "summary": f"Recurrence mismatch at n = {k}."}
            checks.append(error.is_zero)
        if not all(checks):
            return {"status": "inconclusive", "summary": "Could not simplify every recurrence residual."}
        return {"status": "passed", "summary": "Original recurrence satisfied for n = 0 through 10."}

    def _transform_side(self, expr, x_of_z, input_expr, initial_conditions):
        transformed = 0
        for term in Add.make_args(expr.expand()):
            transformed += self._transform_term(term, x_of_z, input_expr, initial_conditions)
        return simplify(transformed)

    def _transform_term(self, term, x_of_z, input_expr, initial_conditions):
        applied = list(term.atoms(AppliedUndef))
        if not applied:
            if term == 0:
                return term
            raise ValueError("Express the forcing sequence using x[n].")
        if len(applied) != 1:
            raise ValueError("Each equation term must contain at most one shifted sequence variable.")
        function_call = applied[0]
        coefficient = simplify(term / function_call)
        shift = simplify(n - function_call.args[0])
        if not shift.is_Integer or coefficient.has(n, x, y):
            raise ValueError("Use linear constant coefficients and integer delays.")
        shift_int = int(shift)
        if function_call.func == y:
            return simplify(coefficient * self._unilateral_output_shift(shift_int, initial_conditions))
        if function_call.func == x:
            return simplify(coefficient * self._unilateral_input_shift(shift_int, x_of_z, input_expr))
        raise ValueError("Only x[n-k] and y[n-k] style terms are supported.")

    def _unilateral_output_shift(self, shift: int, initial_conditions: dict[str, str]):
        if shift < 0:
            raise ValueError("Negative advances are not currently supported.")
        correction = 0
        for index in range(1, shift + 1):
            ic_key = f"y[-{index}]"
            ic_value = exact_coefficients(parse_expression(initial_conditions.get(ic_key, "0")))
            correction += ic_value * z ** (-(shift - index))
        return z ** (-shift) * Yz + correction

    def _unilateral_input_shift(self, shift: int, x_of_z, input_expr):
        if shift < 0:
            raise ValueError("Negative advances are not currently supported.")
        correction = 0
        for index in range(1, shift + 1):
            correction += simplify(input_expr.subs(n, -index)) * z ** (-(shift - index))
        return z ** (-shift) * x_of_z + correction

