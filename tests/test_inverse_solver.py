from sympy import simplify

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression


def test_inverse_solver_right_sided_case():
    solver = InverseZSolver(DerivationEngine(AppConfig()))
    result = solver.solve("z/(z-a)", roc="|z| > |a|")
    assert simplify(parse_expression(result.result_expression) - parse_expression("a^n * u[n]")) == 0


def test_inverse_solver_left_sided_case():
    solver = InverseZSolver(DerivationEngine(AppConfig()))
    result = solver.solve("z/(z-a)", roc="|z| < |a|")
    assert simplify(parse_expression(result.result_expression) - parse_expression("-a^n * u[-n-1]")) == 0

