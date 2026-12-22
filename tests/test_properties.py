"""Analytic identities and independent sample checks for the property engine."""
from math import comb

import numpy as np
import pytest
from sympy import Rational, cancel, diff

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.forward_solver import ForwardZSolver
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression, z
from core.properties import PropertyEngine
from core.roc_engine import roc_bounds
from core.transform_pairs_loader import TransformPairsLoader
from core.validation import check_samples, value_theorems


@pytest.fixture(scope="module")
def forward():
    config = AppConfig()
    return ForwardZSolver(TransformPairsLoader(config), DerivationEngine(config))


@pytest.fixture(scope="module")
def inverse():
    return InverseZSolver(DerivationEngine(AppConfig()))


def equivalent(actual, expected):
    assert cancel(parse_expression(actual) - expected) == 0


@pytest.mark.parametrize("amount", [-5, -2, -1, 0, 1, 2, 5])
@pytest.mark.parametrize("signal, transform", [
    ("delta[n]", 1), ("u[n]", z/(z-1)), ("(1/2)^n*u[n]", 2*z/(2*z-1)),
    ("u[-n-1]", -z/(z-1)),
])
def test_shifts(forward, signal, transform, amount):
    result = forward.solve(f"shift({signal}, {amount})")
    equivalent(result.result_expression, transform*z**(-amount))
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("amount", [-4, -1, 0, 1, 3])
@pytest.mark.parametrize("base", [-2, Rational(1, 2), 3])
def test_native_shifts(base, amount):
    result = PropertyEngine().transform(parse_expression(f"({base})^(n-({amount}))*u[n-({amount})]"))
    assert cancel(result.value - z**(-amount)*z/(z-base)) == 0


@pytest.mark.parametrize("base", [-2, Rational(-1, 2), Rational(1, 3), 1, 2])
@pytest.mark.parametrize("delay", [-2, 0, 3])
def test_reversal(forward, base, delay):
    result = forward.solve(f"reverse(shift(({base})^n*u[n], {delay}))")
    equivalent(result.result_expression, z**delay/(1-base*z))
    assert roc_bounds(result.roc)[1] == 1/abs(Rational(base))
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("base", [-2, Rational(1, 3), Rational(1, 2), 1, 3])
@pytest.mark.parametrize("order", [1, 2, 3, 4, 5])
def test_time_weight_derivative(base, order):
    source = parse_expression(f"n^{order}*({base})^n*u[n]")
    result = PropertyEngine().transform(source)
    expected = z/(z-base)
    for _ in range(order):
        expected = -z*diff(expected, z)
    assert cancel(result.value - expected) == 0


@pytest.mark.parametrize("base", [Rational(-1, 2), 1, 2])
@pytest.mark.parametrize("order", [3, 4, 5, 6])
@pytest.mark.parametrize("side", ["<", ">"])
def test_repeated_pole(inverse, base, order, side):
    result = inverse.solve(f"z/(z-({base}))^{order}", f"|z| {side} {abs(base)}")
    for k, sample in result.sequence_samples:
        expected = 0
        if side == ">" and k >= order-1:
            expected = comb(k, order-1)*float(base)**(k-order+1)
        if side == "<" and k < 0:
            expected = (-1)**order*comb(-k+order-2, order-1)*float(base)**(k-order+1)
        assert sample == pytest.approx(expected)
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("a,b", [(2, 3), (-1, 2), (4, -5), (0, 1), (1, 0)])
@pytest.mark.parametrize("k", [-1, 0, 3])
def test_linearity(forward, a, b, k):
    result = forward.solve(f"{a}*u[n]+({b})*delta[n-({k})]")
    equivalent(result.result_expression, a*z/(z-1) + b*z**(-k))
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("a,b", [(1, 1), (1, 2), (2, 3), (-1, 2), (-1, -1)])
def test_causal_convolution_matches_numpy(forward, a, b):
    result = forward.solve(f"conv(({a})^n*u[n], ({b})^n*u[n])")
    equivalent(result.result_expression, z**2/((z-a)*(z-b)))
    expected = np.convolve(a**np.arange(11), b**np.arange(11))
    observed = dict(result.sequence_samples)
    assert [observed[k] for k in range(11)] == pytest.approx(expected[:11])
    assert result.metadata["time_expression"]
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("signal,roc,expected", [
    ("u[n]-u[n-3]", "|z| > 0", 1 + 1/z + 1/z**2),
    ("conv(delta[n]-delta[n-1], u[n])", "all z", 1),
    ("conv(delta[n-1]-delta[n-2], u[n])", "|z| > 0", 1/z),
    ("reverse(u[n])", "|z| < 1", 1/(1-z)),
    ("reverse(reverse(u[n]))", "|z| > 1", z/(z-1)),
    ("u[-n+2]", "0 < |z| < 1", z**(-2)/(1-z)),
    ("u[n+2]", "|z| > 1", z**3/(z-1)),
    ("(n-2)^2*u[n-2]", "|z| > 1", (z+1)/(z*(z-1)**3)),
    ("conv((1/2)^n*u[n],2^n*u[-n-1])", "1/2 < |z| < 2", -2*z**2/((2*z-1)*(z-2))),
    ("3*shift(u[n], 2)-delta[n-1]", "|z| > 1", 3/(z*(z-1))-1/z),
])
def test_combinations(forward, signal, roc, expected):
    result = forward.solve(signal)
    assert roc_bounds(result.roc) == roc_bounds(roc)
    equivalent(result.result_expression, expected)
    assert result.verification["status"] == "passed"


@pytest.mark.parametrize("signal", [
    "conv(u[n],u[-n-1])", "conv(2^n*u[n],(1/2)^n*u[-n])", "shift(u[n],1/2)",
    "u[n+1/2]", "delta[2*n-1]", "z*u[n]", "u[n^2]", "n^(-1)*u[n]",
])
def test_invalid_inputs(forward, signal):
    with pytest.raises(ValueError):
        forward.solve(signal)


@pytest.mark.parametrize("x,roc,initial,final", [
    ("z/(z-1)", "|z| > 1", "1", "1"),
    ("1/z", "|z| > 0", "0", "0"),
    ("z/(z+1)", "|z| > 1", "1", None),
    ("z/(z-1)^2", "|z| > 1", "0", None),
    ("z/(z-2)", "|z| > 2", "1", None),
    ("z/(z-2)", "|z| < 2", None, None),
    ("z/(z-a)", "|z| > |a|", "1", None),
    ("z^2", "all z", None, None),
    ("3*z/(z-1) + z/(z-1/2)", "|z| > 1", "4", "3"),
    ("z/(z^2+1)", "|z| > 1", "0", None),
    ("2", "all z", "2", "0"),
    ("0", "all z", "0", "0"),
])
def test_value_theorems(x, roc, initial, final):
    values = value_theorems(parse_expression(x), roc)
    assert values["initial"] == initial
    assert values["final"] == final
    assert bool(values["reason"]) == (final is None)


def test_independent_verification_detects_an_error():
    assert check_samples(z/(z-1), "|z| > 1", [(0, 0)])["status"] == "failed"
    assert check_samples(z/(z-1), "|z| < 1", [(0, 0)])["status"] == "passed"
    assert check_samples(z, "all z", [])["status"] == "inconclusive"


@pytest.mark.parametrize("signal", [
    "((1/2)^n+(1/3)^n)*u[n]", "n^2*(1/2)^n*u[n]",
    "shift((1/2)^n*sin(pi*n/4)*u[n],2)", "cos(pi*n/3)*u[-n-1]",
    "reverse(shift((1/2)^n*u[n],-2))", "conv(delta[n]-2*delta[n-1],2^n*u[n]+u[n])",
])
def test_compound_signals(forward, signal):
    result = forward.solve(signal)
    assert result.verification["status"] == "passed"
    if signal.startswith("conv"):
        assert roc_bounds(result.roc) == (1, None)


def test_recurrence_check(forward, inverse):
    from core.difference_equation_solver import DifferenceEquationSolver
    solver = DifferenceEquationSolver(forward, inverse, forward.derivation_engine)
    result = solver.solve("y[n]-0.5*y[n-1]=x[n]+x[n-1]", "shift(u[n], 2)", {"y[-1]": "2"})
    assert result.verification["status"] == "passed"
    assert dict(result.sequence_samples)[2] == pytest.approx(1.25)
    with pytest.raises(ValueError, match="causal"):
        solver.solve("y[n]=x[n]", "u[-n]")
