from __future__ import annotations

import re
from dataclasses import dataclass

from sympy import Eq, Function, Integer, Symbol, pi
from sympy.core.function import FunctionClass
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)


n = Symbol("n", integer=True)
z = Symbol("z")

x = Function("x")
y = Function("y")
conv = Function("conv", nargs=2)
shift = Function("shift", nargs=2)
reverse = Function("reverse", nargs=1)


class u(Function):  # noqa: N801 - prints as u(...)
    nargs = 1

    @classmethod
    def eval(cls, argument):
        if argument.is_integer and argument.is_number:
            return Integer(1) if int(argument) >= 0 else Integer(0)
        if argument.is_zero:
            return Integer(1)


class delta(Function):  # noqa: N801 - prints as delta(...)
    nargs = 1

    @classmethod
    def eval(cls, argument):
        if argument.is_integer and argument.is_number:
            return Integer(1) if int(argument) == 0 else Integer(0)
        if argument.is_zero:
            return Integer(1)


TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application, convert_xor)


def _preprocess(text: str) -> str:
    normalized = text.strip().replace("^", "**")
    normalized = re.sub(r"([A-Za-z_]\w*)\s*\[", r"\1(", normalized)
    normalized = normalized.replace("]", ")")
    return normalized


def _locals() -> dict[str, FunctionClass | Symbol | object]:
    return {
        "conv": conv,
        "shift": shift,
        "reverse": reverse,
        "n": n,
        "z": z,
        "pi": pi,
        "u": u,
        "delta": delta,
        "x": x,
        "y": y,
    }


def parse_expression(text: str):
    if not text or not text.strip():
        raise ValueError("Expression is required.")
    prepared = _preprocess(text)
    return parse_expr(prepared, local_dict=_locals(), transformations=TRANSFORMATIONS, evaluate=True)


@dataclass(slots=True)
class ParsedEquation:
    left: object
    right: object


def parse_equation(text: str) -> ParsedEquation:
    if "=" not in text:
        raise ValueError("Equation must contain '='.")
    left_text, right_text = text.split("=", maxsplit=1)
    return ParsedEquation(parse_expression(left_text), parse_expression(right_text))


def as_equation(text: str) -> Eq:
    parsed = parse_equation(text)
    return Eq(parsed.left, parsed.right)
