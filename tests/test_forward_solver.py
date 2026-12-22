from sympy import simplify

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.forward_solver import ForwardZSolver
from core.parser import parse_expression
from core.transform_pairs_loader import TransformPairsLoader


def test_forward_solver_for_exponential():
    config = AppConfig()
    solver = ForwardZSolver(TransformPairsLoader(config), DerivationEngine(config))
    result = solver.solve("(1/2)^n * u[n]")
    assert simplify(parse_expression(result.result_expression) - parse_expression("z/(z-1/2)")) == 0
    assert result.roc == "|z| > |1/2|"


def test_forward_solver_for_delta():
    config = AppConfig()
    solver = ForwardZSolver(TransformPairsLoader(config), DerivationEngine(config))
    result = solver.solve("delta[n]")
    assert result.result_expression == "1"

