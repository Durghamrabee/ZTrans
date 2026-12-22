"""Bilateral Z-transform rules for sums, operators and one-sided sequences."""
from __future__ import annotations

from dataclasses import dataclass

from sympy import (
    Abs, Add, Derivative, Expr, Integer, Mul, Poly, Sum, Symbol, cancel,
    cos, diff, expand_mul, factor, oo, roots, simplify, sin,
)

from core.derivation_engine import Derivation, plain as show
from core.parser import conv, delta, n, reverse, shift, u, z
from core.roc_engine import Region


@dataclass(frozen=True)
class Spectrum:
    value: Expr
    # Strict radial constraints from the infinite tails. Handle zero separately
    # from the denominator after cancellations, including advances and delays.
    right: tuple[Expr, ...] = ()
    left: tuple[Expr, ...] = ()

    def reduced(self) -> Spectrum:
        right, left = set(self.right), set(self.left)
        if any(r.free_symbols for r in right | left) and (len(right) > 1 or len(left) > 1):
            raise ValueError("Specify numerical bases to order the ROC boundaries.")
        lower = max(right, default=None)
        upper = min(left, default=None)
        if lower is not None and upper is not None and (lower - upper).is_nonnegative:
            raise ValueError("Empty ROC: the component sequences have no common convergence region.")
        den = cancel(self.value).as_numer_denom()[1]
        if not den.has(z):
            return Spectrum(self.value)
        # Retain only radii of surviving poles after addition or convolution.
        if len(right | left) > 1 or den.subs(z, 0) == 0:
            found = roots(den, z)
            if sum(found.values()) == Poly(den, z).degree():
                active = {simplify(Abs(p)) for p in found}
                right &= active
                left &= active
        return Spectrum(self.value, tuple(right), tuple(left))

    def region(self) -> Region:
        part = self.reduced()
        lower = max(part.right, default=None)
        upper = min(part.left, default=None)
        den = cancel(part.value).as_numer_denom()[1]
        if lower is None and den.subs(z, 0) == 0:
            lower = Integer(0)
        return Region(lower, upper)


def _affine(expr: Expr) -> tuple[Expr, Expr]:
    slope = expr.diff(n)
    if slope.has(n):
        raise ValueError("Expected an affine index such as n-2 or -n+1.")
    return slope, expr.subs(n, 0)


def _index(arg: Expr) -> tuple[int, int]:
    slope, offset = _affine(arg)
    if slope not in (-1, 1) or not offset.is_Integer:
        raise ValueError("Step and impulse indices need ±n and an integer offset.")
    return int(slope), int(-offset * slope)


def expand_motion(expr: Expr) -> Expr:
    """Apply time operators to an ordinary sequence before direct sampling."""
    if expr.func == shift:
        source, amount = expr.args
        if not amount.is_Integer:
            raise ValueError("Time shifts must be integers.")
        return expand_motion(source).subs(n, n - amount)
    if expr.func == reverse:
        return expand_motion(expr.args[0]).subs(n, -n)
    if not expr.has(shift, reverse):
        return expr
    return expr.func(*(expand_motion(arg) for arg in expr.args))


class PropertyEngine:
    def __init__(self, trace: Derivation | None = None):
        self.trace = trace or Derivation("result_only")

    def transform(self, expr: Expr) -> Spectrum:
        if expr.has(z):
            raise ValueError("Enter a time sequence in n, without the transform variable z.")
        if expr == 0:
            return Spectrum(Integer(0))
        if expr.is_Add or expr.func == conv:
            parts = []
            for index, term in enumerate(expr.args, 1):
                if self.trace.book:
                    self.trace.equation(f"Transform component {index} separately.", f"x_{index}[n]", term)
                part = self.transform(term).reduced()
                parts.append(part)
                if self.trace.book:
                    self.trace.region(f"Convergence region for component {index}.", part.region())
            if expr.func == conv:
                value = parts[0].value * parts[1].value
                self.trace.equation("Convolution in time gives multiplication in the z-domain.",
                                    Mul(parts[0].value, parts[1].value, evaluate=False), cancel(value))
            else:
                value = sum(part.value for part in parts)
                self.trace.equation("By linearity, add the component transforms over a common denominator.",
                                    Add(*(p.value for p in parts), evaluate=False), cancel(value))
            result = Spectrum(cancel(value), tuple(r for p in parts for r in p.right),
                              tuple(r for p in parts for r in p.left))
            return result.reduced()
        if expr.func == shift:
            signal, amount = expr.args
            if not amount.is_Integer:
                raise ValueError("Time shifts must be integers.")
            part = self.transform(signal)
            if self.trace.book:
                self.trace.add("Changing the summation index by k leaves the factor z^(-k).",
                               "x[n-k] <-> z^(-k) X(z)", r"x[n-k]\quad\longleftrightarrow\quad z^{-k}X(z)")
            self.trace.equation(f"Apply the time shift with k = {amount}.",
                                Mul(z**(-amount), part.value, evaluate=False), cancel(part.value*z**(-amount)))
            return Spectrum(part.value * z**(-amount), part.right, part.left)
        if expr.func == reverse:
            part = self.transform(expr.args[0])
            if self.trace.book:
                self.trace.add("Replacing n by -n changes every power of z to its reciprocal.",
                               "x[-n] <-> X(1/z)", r"x[-n]\quad\longleftrightarrow\quad X(1/z)")
            self.trace.pair("Substitute 1/z and invert the radial bounds.", expr, cancel(part.value.subs(z, 1/z)))
            return Spectrum(part.value.subs(z, 1/z), tuple(1/r for r in part.left),
                            tuple(1/r for r in part.right))

        factors = Mul.make_args(expr)
        operators = [f for f in factors if f.func in (conv, shift, reverse)]
        if len(operators) == 1:
            part = self.transform(operators[0])
            return self._weight(part, expr / operators[0])
        if expr.is_Mul and any(f.is_Add and not f.is_polynomial(n) for f in factors):
            expanded = expand_mul(expr)
            if expanded != expr:
                return self.transform(expanded)
        impulses = [f for f in factors if f.func == delta]
        if impulses:
            impulse = impulses[0]
            _, k = _index(impulse.args[0])
            amplitude = (expr / impulse).subs(n, k)
            if amplitude.has(u, delta, shift, reverse, conv) or amplitude.is_finite is False:
                raise ValueError("Undefined impulse amplitude.")
            if self.trace.book:
                self.trace.add("An impulse contributes at just one index.", "delta[n-k] <-> z^(-k)",
                               r"\delta[n-k]\quad\longleftrightarrow\quad z^{-k}")
            self.trace.pair(f"At n = {k} the impulse has weight {show(amplitude)}.", expr, amplitude*z**(-k))
            return Spectrum(amplitude * z**(-k))

        gates = [f for f in factors if f.func == u]
        if len(gates) != 1:
            raise ValueError("Use a shifted step or impulse for each term, or conv(x, h).")
        direction, start = _index(gates[0].args[0])
        polynomial = base = Integer(1)
        wave = None
        for f in factors:
            if f == gates[0]:
                continue
            if f.is_polynomial(n):
                polynomial *= f
            elif f.is_Pow and not f.base.has(n):
                rate, offset = _affine(f.exp)
                if not rate.is_Integer or f.base == 0:
                    raise ValueError("Use a nonzero exponential base and integer index slope.")
                base *= f.base**rate
                polynomial *= f.base**offset
            elif f.func in (sin, cos) and wave is None:
                wave = f
            else:
                raise ValueError(f"Unsupported sequence factor: {show(f)}.")
        # Sum over n = start + direction*m, m >= 0.
        ratio = (base/z)**direction
        value = (base/z)**start
        if wave is None:
            value /= 1 - ratio
        else:
            omega, phase = _affine(wave.args[0])
            if omega.is_real is False:
                raise ValueError("Use a real sinusoidal frequency.")
            angle = omega*start + phase
            value *= (wave.func(angle) - ratio*wave.func(angle-direction*omega)) / (
                1 - 2*ratio*cos(omega) + ratio**2)
        if self.trace.enabled:
            m = Symbol("m", integer=True, nonnegative=True)
            index = start + direction*m
            if self.trace.book:
                self.trace.equation("Re-index the unit step so m starts at zero.", "n", index)
                self.trace.equation("The envelope is a geometric progression with this ratio.", "r", ratio)
                if wave is None:
                    self.trace.add("The series converges when |r| < 1.",
                                   "sum r^m = 1/(1-r)", r"\sum_{m=0}^{\infty}r^m=\frac{1}{1-r}")
                else:
                    self.trace.equation("Insert the shifted angle into the sinusoid.", "t", omega*index + phase)
                    self.trace.add("Split the sinusoid into rotating exponentials and sum the two geometric series.",
                                   "Common denominator = 1 - 2*r*cos(w) + r^2",
                                   r"(1-re^{i\omega})(1-re^{-i\omega})=1-2r\cos(\omega)+r^2")
            term = (base/z)**start * ratio**m
            if wave is not None:
                term *= wave.subs(n, index)
            self.trace.equation(f"Sum the series from n = {start} in steps of {direction}.",
                                Sum(term, (m, 0, oo)), value)
            if self.trace.book:
                reduced = factor(value)
                if value != reduced:
                    self.trace.equation("Clear the negative powers and factor.", value, reduced)
        radius = simplify(Abs(base))
        part = Spectrum(value, (radius,)) if direction == 1 else Spectrum(value, left=(radius,))
        return self._weight(part, polynomial)

    def _weight(self, part: Spectrum, weight: Expr) -> Spectrum:
        if not weight.is_polynomial(n):
            raise ValueError("Expected a polynomial time weight.")
        poly = Poly(weight, n)
        if poly.degree() > 0:
            self.trace.add(f"Apply the polynomial {show(weight)} using the time-weighting rule.",
                           "n x[n] <-> -z dX(z)/dz", r"n x[n]\quad\longleftrightarrow\quad -z\frac{dX(z)}{dz}")
            if self.trace.book:
                self.trace.add("Differentiating z^(-n) brings down -n. Multiplication by -z restores the power.",
                               "-z d(z^(-n))/dz = n z^(-n)",
                               r"-z\frac{d}{dz}z^{-n}=n z^{-n}")
        # Horner evaluation of P(-z*d/dz) X(z).
        value = Integer(0)
        for index, coefficient in enumerate(poly.all_coeffs()):
            previous = value
            derivative = diff(previous, z)
            value = cancel(-z*derivative + coefficient*part.value)
            if not self.trace.enabled:
                continue
            if index == 0:
                if coefficient != 1:
                    self.trace.equation("Multiply by the leading coefficient.",
                                        Mul(coefficient, part.value, evaluate=False), value)
                continue
            if self.trace.book:
                self.trace.equation("Differentiate the previous expression.",
                                    Derivative(previous, z, evaluate=False), factor(derivative))
            operation = Mul(-z, Derivative(previous, z, evaluate=False), evaluate=False)
            if coefficient:
                operation += coefficient*part.value
            self.trace.equation(f"Apply the time-weighting rule, step {index} of {poly.degree()}.",
                                operation, factor(value))
        return Spectrum(value, part.right, part.left)
