import pytest
from sympy import simplify

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.difference_equation_solver import DifferenceEquationSolver
from core.forward_solver import ForwardZSolver
from core.hz_analyzer import HzAnalyzer
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression
from core.roc_engine import RocEngine
from core.transform_pairs_loader import TransformPairsLoader
from plotting.roc_plot import _numeric_roc


@pytest.fixture(scope="module")
def solvers():
    config = AppConfig()
    derivation = DerivationEngine(config)
    forward = ForwardZSolver(TransformPairsLoader(config), derivation)
    inverse = InverseZSolver(derivation)
    return forward, inverse, DifferenceEquationSolver(forward, inverse, derivation)


@pytest.mark.parametrize("roc", ["|z| > 0.5", "1/2 < |z|", "|z| > |-0.5|", "Abs(z)>Abs(1/2)"])
def test_equivalent_radii(solvers, roc):
    result = solvers[1].solve("z/(z-1/2)", roc)
    assert dict(result.sequence_samples)[2] == pytest.approx(0.25)


def test_different_radius_is_not_equivalent(solvers):
    with pytest.raises(ValueError, match="ROC"):
        solvers[1].solve("z/(z-1/2)", "|z| > 0.500001")


@pytest.mark.parametrize("expression", [
    "z/(z-1/2)+z/(z+1/2)", "z/(z^2+1/4)", "z/(z-1/2)^2",
])
def test_equal_radii_have_only_two_regions(solvers, expression):
    inverse = solvers[1]
    result = inverse.solve(expression, "|z| > 0.5")
    assert len(result.alternative_forms) == 2
    with pytest.raises(ValueError, match="ROC"):
        inverse.solve(expression, "0.5 < |z| < 0.5")


def test_nearby_distinct_poles_keep_their_annulus(solvers):
    result = solvers[1].solve("z/(z-0.5)+z/(z-0.5000001)", "0.5 < |z| < 0.5000001")
    assert result.class_type == "two-sided"
    samples = dict(result.sequence_samples)
    assert samples[0] == 1
    assert samples[-1] == pytest.approx(-1 / 0.5000001)


@pytest.mark.parametrize("signal", ["1/z", "2 - 3/z + 4/z^2"])
def test_fir_with_delays(solvers, signal):
    result = HzAnalyzer(inverse_solver=solvers[1]).analyze(signal)
    assert "FIR" in result.filter_notes[0]
    assert len(result.possible_roc) == 1
    assert "delta" in result.impulse_response
    assert _numeric_roc(result.possible_roc[0]) == ("outside", 0.0)


def test_origin_and_nonzero_pole(solvers):
    expr = "1/(z*(z-1/2))"
    assert RocEngine().possible_inverse_rocs(parse_expression(expr)) == ["0 < |z| < 1/2", "|z| > 1/2"]
    result = solvers[1].solve(expr, "0 < |z| < 0.5")
    assert dict(result.sequence_samples)[1] == -2


def test_hz_checks_roc_and_does_not_introduce_origin(solvers):
    analyzer = HzAnalyzer(inverse_solver=solvers[1])
    result = analyzer.analyze("1/(z-1/2)", "|z| < 0.5")
    assert "IIR" in result.filter_notes[0]
    assert "not available" not in result.impulse_response
    with pytest.raises(ValueError, match="ROC"):
        analyzer.analyze("1/(z-1/2)", "|z| < 0")


@pytest.mark.parametrize("initial", ["0", "2"])
def test_impulse_response_with_initial_condition(solvers, initial):
    result = solvers[2].solve("y[n]-0.5*y[n-1]=x[n]", "delta[n]", {"y[-1]": initial})
    samples = dict(result.sequence_samples)
    for k in range(7):
        assert samples[k] == pytest.approx((1 + int(initial)/2) * 0.5**k)


def test_two_sided_round_trip(solvers):
    forward, inverse, _ = solvers
    result = forward.solve("(1/2)^n*u[n]-2^n*u[-n-1]")
    assert simplify(parse_expression(result.result_expression) - parse_expression("z/(z-1/2)+z/(z-2)")) == 0
    restored = inverse.solve(result.result_expression, result.roc)
    assert dict(restored.sequence_samples) == pytest.approx(dict(result.sequence_samples))
    assert _numeric_roc(result.roc) == ("annulus", 0.5, 2.0)


@pytest.mark.parametrize("signal", ["2^n*u[n]-(1/2)^n*u[-n-1]", "2^n*u[n]-(-2)^n*u[-n-1]"])
def test_empty_forward_intersection_is_rejected(solvers, signal):
    with pytest.raises(ValueError, match="ROC"):
        solvers[0].solve(signal)


def test_scaled_double_pole(solvers):
    result = solvers[1].solve("z/(2*(z-1)^2)", "|z| > 1")
    samples = dict(result.sequence_samples)
    assert [samples[k] for k in range(5)] == [0, 0.5, 1, 1.5, 2]


def test_cancellation_leaves_only_a_delay(solvers):
    result = HzAnalyzer(inverse_solver=solvers[1]).analyze("(z-1)/(z*(z-1))", "z != 0")
    assert result.poles == ["0"]
    assert "FIR" in result.filter_notes[0]
    assert "BIBO stable" in result.stability_notes[0]
    assert result.impulse_response == "delta(n - 1)"


def test_default_hz_response_and_plot_use_the_same_region(solvers):
    result = HzAnalyzer(inverse_solver=solvers[1]).analyze("z/(z-1/2)")
    assert _numeric_roc(result.possible_roc[0]) == ("outside", 0.5)
    assert "not BIBO stable" in result.stability_notes[1]
    assert "u(n)" in result.impulse_response
