from sympy import simplify

from core.parser import parse_expression
from core.roc_engine import RocEngine


def test_roc_engine_finds_poles_and_rocs():
    engine = RocEngine()
    poles, zeros = engine.poles_and_zeros(parse_expression("z/(z-1/2)"))
    assert poles == ["1/2"]
    assert zeros == ["0"]
    assert engine.possible_inverse_rocs(parse_expression("z/(z-1/2)")) == ["|z| < 1/2", "|z| > 1/2"]

