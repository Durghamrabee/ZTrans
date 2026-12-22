from sympy import simplify

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.difference_equation_solver import DifferenceEquationSolver
from core.forward_solver import ForwardZSolver
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression
from core.transform_pairs_loader import TransformPairsLoader


def test_difference_equation_solver_returns_expected_output():
    config = AppConfig()
    derivation = DerivationEngine(config)
    forward = ForwardZSolver(TransformPairsLoader(config), derivation)
    inverse = InverseZSolver(derivation)
    solver = DifferenceEquationSolver(forward, inverse, derivation)
    result = solver.solve("y[n] - 0.5*y[n-1] = x[n]", "u[n]", {"y[-1]": "0"})
    assert simplify(parse_expression(result.output_expression) - parse_expression("(2 - (1/2)^n) * u[n]")) == 0

