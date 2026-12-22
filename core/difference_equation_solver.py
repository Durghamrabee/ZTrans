from __future__ import annotations

from sympy import Add, Eq, Symbol, simplify, solve
from sympy.core.function import AppliedUndef

from core.derivation_engine import DerivationEngine
from core.inverse_solver import InverseZSolver
from core.models import DifferenceEquationResult
from core.normalizer import to_display_string
from core.parser import n, parse_equation, parse_expression, x, y, z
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
        parsed = parse_equation(equation_text)
        equation = Eq(parsed.left, parsed.right)
        forward_result = self.forward_solver.solve(input_expression, derivation_style="result_only")
        x_of_z = parse_expression(forward_result.result_expression)
        input_expr = parse_expression(input_expression)

        lhs_transformed = self._transform_side(parsed.left, x_of_z, input_expr, initial_conditions)
        rhs_transformed = self._transform_side(parsed.right, x_of_z, input_expr, initial_conditions)
        solved = solve(Eq(lhs_transformed, rhs_transformed), Yz)
        if not solved:
            raise ValueError("Unable to isolate Y(z) from the transformed equation.")
        y_of_z = simplify(solved[0])

        poles = self.inverse_solver.roc_engine.poles_and_zeros(y_of_z)[0]
        if poles:
            try:
                numeric_radii = [abs(complex(parse_expression(pole).evalf())) for pole in poles]
                roc = f"|z| > {max(numeric_radii):.6g}"
            except Exception:
                roc = f"|z| > {poles[0]}"
        else:
            roc = "all z"

        try:
            inverse = self.inverse_solver.solve(to_display_string(y_of_z), roc=roc, derivation_style=derivation_style)
            output_expression = inverse.result_expression
            sequence_samples = inverse.sequence_samples
        except Exception:
            output_expression = "Inverse result not available for the current expression."
            sequence_samples = []

        steps = self.derivation_engine.render(
            "difference_equation",
            derivation_style,
            {
                "equation": equation_text,
                "input_expression": input_expression,
                "y_of_z": to_display_string(y_of_z),
                "roc": roc,
            },
        )
        steps.append(f"Transformed equation: {to_display_string(lhs_transformed)} = {to_display_string(rhs_transformed)}")
        notes = ["Uses the unilateral Z-transform for the output sequence and applies provided initial conditions."]

        return DifferenceEquationResult(
            equation=equation_text,
            input_expression=input_expression,
            transformed_equation=f"{to_display_string(lhs_transformed)} = {to_display_string(rhs_transformed)}",
            y_of_z=to_display_string(y_of_z),
            output_expression=output_expression,
            roc=roc,
            steps=steps,
            notes=notes,
            sequence_samples=sequence_samples,
        )

    def _transform_side(self, expr, x_of_z, input_expr, initial_conditions):
        transformed = 0
        for term in Add.make_args(simplify(expr)):
            transformed += self._transform_term(term, x_of_z, input_expr, initial_conditions)
        return simplify(transformed)

    def _transform_term(self, term, x_of_z, input_expr, initial_conditions):
        applied = list(term.atoms(AppliedUndef))
        if not applied:
            return simplify(term)
        if len(applied) != 1:
            raise ValueError("Each equation term must contain at most one shifted sequence variable.")
        function_call = applied[0]
        coefficient = simplify(term / function_call)
        shift = simplify(n - function_call.args[0])
        if shift.has(n):
            raise ValueError("Unsupported non-constant shift in difference equation.")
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
            ic_value = parse_expression(initial_conditions.get(ic_key, "0"))
            correction += ic_value * z ** (-(shift - index))
        return z ** (-shift) * Yz + correction

    def _unilateral_input_shift(self, shift: int, x_of_z, input_expr):
        if shift < 0:
            raise ValueError("Negative advances are not currently supported.")
        correction = 0
        for index in range(1, shift + 1):
            correction += simplify(input_expr.subs(n, -index)) * z ** (-(shift - index))
        return z ** (-shift) * x_of_z + correction

