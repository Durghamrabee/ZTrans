"""Bilateral Z-transform rules for sums, operators and one-sided sequences."""
from __future__ import annotations

from dataclasses import dataclass

from sympy import Abs, Expr, Integer, Mul, Poly, cancel, cos, diff, expand_mul, roots, simplify, sin

from core.normalizer import to_display_string as show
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
    def __init__(self):
        self.steps: list[str] = []

    def transform(self, expr: Expr) -> Spectrum:
        if expr.has(z):
            raise ValueError("Enter a time sequence in n, without the transform variable z.")
        if expr == 0:
            return Spectrum(Integer(0))
        if expr.is_Add or expr.func == conv:
            parts = [self.transform(term).reduced() for term in expr.args]
            if expr.func == conv:
                value = parts[0].value * parts[1].value
                self.steps.append(f"Convolution: multiply the transforms to get {show(value)}.")
            else:
                value = sum(part.value for part in parts)
                self.steps.append(f"Linearity: add the {len(parts)} transforms to get {show(value)}.")
            result = Spectrum(cancel(value), tuple(r for p in parts for r in p.right),
                              tuple(r for p in parts for r in p.left))
            return result.reduced()
        if expr.func == shift:
            signal, amount = expr.args
            if not amount.is_Integer:
                raise ValueError("Time shifts must be integers.")
            part = self.transform(signal)
            self.steps.append(f"Time shift by {amount}: multiply by z^({-amount}).")
            return Spectrum(part.value * z**(-amount), part.right, part.left)
        if expr.func == reverse:
            part = self.transform(expr.args[0])
            self.steps.append("Time reversal: substitute 1/z for z and invert the ROC bounds.")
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
            self.steps.append(f"Sample the amplitude at n = {k}, giving {show(amplitude)} z^({-k}).")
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
        self.steps.append(f"Sum from n = {start} with step {direction}: {show(cancel(value))}.")
        radius = simplify(Abs(base))
        part = Spectrum(value, (radius,)) if direction == 1 else Spectrum(value, left=(radius,))
        return self._weight(part, polynomial)

    def _weight(self, part: Spectrum, weight: Expr) -> Spectrum:
        if not weight.is_polynomial(n):
            raise ValueError("Expected a polynomial time weight.")
        poly = Poly(weight, n)
        if poly.degree() > 0:
            self.steps.append(f"For {show(weight)}, apply -z d/dz once for each power of n.")
        elif weight != 1:
            self.steps.append(f"Multiply by {show(weight)}.")
        # Horner evaluation of P(-z*d/dz) X(z).
        value = Integer(0)
        for coefficient in poly.all_coeffs():
            value = cancel(-z*diff(value, z) + coefficient*part.value)
        return Spectrum(value, part.right, part.left)
