"""Value theorems and independent checks of bilateral transform samples."""
from __future__ import annotations

from math import isfinite, sqrt

import numpy as np
from sympy import Abs, Expr, Poly, cancel, lambdify, roots, simplify

from core.normalizer import to_display_string
from core.parser import z
from core.roc_engine import roc_bounds


def value_theorems(expr: Expr, roc: str) -> dict:
    """Apply the causal versions only. A proper outer transform is causal."""
    numerator, denominator = cancel(expr).as_numer_denom()
    p, q = Poly(numerator, z), Poly(denominator, z)
    _, upper = roc_bounds(roc)
    result = {"initial": None, "final": None, "reason": ""}
    if upper is not None or p.degree() > q.degree():
        result["reason"] = "The causal value theorems require a right-sided sequence with no advances."
        return result
    result["initial"] = "0" if p.degree() < q.degree() else to_display_string(simplify(p.LC()/q.LC()))
    residual = cancel((z-1)*expr/z)
    den = Poly(residual.as_numer_denom()[1], z)
    poles = roots(den, z)
    if sum(poles.values()) != den.degree() or any((Abs(a)-1).is_negative is not True for a in poles):
        result["reason"] = "Final value withheld: all poles of (1 - z^(-1)) X(z) must be strictly inside the unit circle."
        return result
    result["final"] = to_display_string(simplify(residual.subs(z, 1)))
    return result


def value_notes(values: dict) -> list[str]:
    notes = []
    if values["initial"] is not None:
        notes.append("Initial value x[0] = " + values["initial"])
    if values["final"] is not None:
        notes.append("Final value as n tends to infinity = " + values["final"])
    if values["reason"]:
        notes.append(values["reason"])
    return notes


def check_samples(expr: Expr, roc: str, samples: list) -> dict:
    """Recover Laurent coefficients by quadrature on a circle inside the ROC."""
    def unavailable(reason):
        return {"status": "inconclusive", "summary": "Numeric check unavailable. " + reason}

    if not samples or expr.free_symbols - {z}:
        return unavailable("Numeric parameters and time samples are required.")
    try:
        lower, upper = roc_bounds(roc)
        lo = float(lower or 0)
        hi = float(upper) if upper is not None else None
        if hi is None:
            radius = max(1., 1.4*lo)
        elif lo:
            radius = sqrt(lo*hi)
        else:
            radius = min(1., hi/1.4)
        if not isfinite(radius) or radius <= lo or (hi is not None and radius >= hi):
            return unavailable("No usable contour.")
        evaluate = lambdify(z, expr, "numpy")
        indices = np.array([k for k, _ in samples])
        expected = np.array([v for _, v in samples], dtype=complex)
        with np.errstate(all="raise"):
            def recover(size):
                points = radius*np.exp(2j*np.pi*np.arange(size)/size)
                values = np.broadcast_to(evaluate(points), (size,))
                return np.fft.ifft(values)[indices % size] * radius**indices

            a, b = recover(256), recover(509)
        if not np.isfinite(expected).all() or not np.isfinite(b).all():
            return unavailable("Non-finite samples.")
        if not np.allclose(a, b, rtol=1e-7, atol=1e-8):
            return unavailable("Contour estimates did not converge.")
        error = float(np.max(np.abs(expected-b)))
        status = "passed" if np.allclose(expected, b, rtol=1e-6, atol=1e-7) else "failed"
        return {"status": status, "max_error": error, "radius": radius, "count": len(samples),
                "summary": f"Contour check {status} for {len(samples)} samples at radius {radius:.6g}. "
                           f"Maximum absolute error {error:.3g}."}
    except (ArithmeticError, ValueError, TypeError, NameError):
        return unavailable("Use numerical bounds and a well-conditioned contour.")
