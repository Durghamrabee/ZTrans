from sympy import simplify

from core.parser import n, parse_equation, parse_expression


def test_parser_handles_bracket_notation():
    expr = parse_expression("(1/3)^n * sin(pi*n/4) * u[n]")
    assert "u(n)" in str(expr)
    assert expr.has(n)


def test_parser_handles_difference_equation():
    equation = parse_equation("y[n] - 0.5*y[n-1] = x[n]")
    assert "y(n - 1)" in str(equation.left)
    assert str(equation.right) == "x(n)"

