from __future__ import annotations

from math import pi as math_pi

import numpy as np
from sympy import E, I, N, Poly, cancel, factor, simplify

from core.derivation_engine import Derivation
from core.inverse_solver import InverseZSolver
from core.models import HzAnalysisResult
from core.normalizer import to_display_string
from core.parser import parse_expression, z
from core.roc_engine import RocEngine, exact_coefficients, roc_bounds


class HzAnalyzer:
    def __init__(self, roc_engine: RocEngine | None = None, inverse_solver: InverseZSolver | None = None) -> None:
        self.roc_engine = roc_engine or RocEngine()
        self.inverse_solver = inverse_solver

    def analyze(self, expression_text: str, roc: str = "", derivation_style: str = "exam_steps") -> HzAnalysisResult:
        trace = Derivation(derivation_style)
        expr = cancel(exact_coefficients(parse_expression(expression_text)))
        poles, zeros = self.roc_engine.poles_and_zeros(expr)
        regions = self.roc_engine.possible_inverse_rocs(expr)
        # The first entry is also the one plotted and used for h[n].
        regions.reverse()
        roc = roc.strip()
        if roc:
            requested = roc_bounds(roc)
            regions = [item for item in regions if roc_bounds(item) == requested]
            if not regions:
                raise ValueError("The supplied ROC does not match the poles of H(z).")
        possible_roc = [roc] if roc else regions

        causality_notes = self._causality_notes(regions)
        stability_notes = self._stability_notes(regions)
        magnitude_summary, phase_summary = self._frequency_summary(expr)
        filter_notes = self._filter_notes(expr, zeros)
        if trace.enabled:
            trace.equation("Cancel common factors before locating poles and zeros.", "H(z)", factor(expr))
            numerator, denominator = expr.as_numer_denom()
            if poles:
                trace.equation("Solve for the poles. The roots are " + ", ".join(poles) + ".",
                               factor(denominator), 0)
            if zeros:
                trace.equation("Solve for the zeros. The roots are " + ", ".join(zeros) + ".",
                               factor(numerator), 0)
            trace.add(filter_notes[0])
            for note in stability_notes:
                trace.add(note)
            if not roc and len(regions) > 1:
                trace.add("No ROC was supplied. Use the outer region for the displayed impulse response.")
        impulse_response = ""
        if self.inverse_solver is not None:
            try:
                target_roc = regions[0]
                response = self.inverse_solver.solve(expression_text, target_roc,
                                                     derivation_style=derivation_style, sequence_name="h")
                impulse_response = response.result_expression
                trace.steps.extend(response.worked_steps)
            except (ValueError, NotImplementedError):
                impulse_response = "Impulse response not available for the selected ROC."

        return HzAnalysisResult(
            expression=expression_text,
            simplified_expression=to_display_string(expr),
            poles=poles,
            zeros=zeros,
            possible_roc=possible_roc,
            causality_notes=causality_notes,
            stability_notes=stability_notes,
            impulse_response=impulse_response,
            magnitude_summary=magnitude_summary,
            phase_summary=phase_summary,
            filter_notes=filter_notes,
            steps=trace.text(),
            worked_steps=trace.steps,
        )

    def _frequency_summary(self, expr) -> tuple[str, str]:
        omegas = np.linspace(0.0, math_pi, 256)
        values = []
        for omega in omegas:
            value = complex(N(expr.subs(z, E ** (I * omega))))
            values.append(value)
        magnitudes = np.abs(values)
        peak_index = int(np.argmax(magnitudes))
        peak_omega = omegas[peak_index]
        magnitude_summary = f"Peak |H(e^jω)| ≈ {magnitudes[peak_index]:.4g} near ω ≈ {peak_omega:.3f} rad."
        phase_summary = f"Phase at ω = 0 is approximately {np.angle(values[0]):.4g} rad."
        return magnitude_summary, phase_summary

    def _filter_notes(self, expr, zeros) -> list[str]:
        notes: list[str] = []
        # A reduced Laurent polynomial is FIR, including a pure delay z^(-k).
        numerator, denominator = expr.as_numer_denom()
        if not (numerator.is_polynomial(z) and denominator.is_polynomial(z)):
            notes.append("FIR/IIR classification requires a rational transfer function.")
        elif Poly(denominator, z).is_monomial:
            notes.append("FIR: only finitely many shifted impulses remain after cancellation.")
        else:
            notes.append("IIR: a nonzero pole remains after cancellation.")
        if len(zeros) == 0:
            notes.append("No finite zeros were detected.")
        if simplify(expr.subs(z, 1)) == 0:
            notes.append("A zero at z = 1 suppresses the DC component.")
        return notes

    def _causality_notes(self, possible_roc: list[str]) -> list[str]:
        notes = []
        if any(item.startswith("|z| >") for item in possible_roc):
            notes.append("An outer ROC corresponds to a causal realization.")
        if any(item.startswith("|z| <") for item in possible_roc):
            notes.append("An inner ROC corresponds to an anti-causal realization.")
        if any("< |z| <" in item for item in possible_roc):
            notes.append("An annular ROC corresponds to a two-sided impulse response.")
        return notes

    def _stability_notes(self, regions: list[str]) -> list[str]:
        notes = []
        for region in regions:
            lower, upper = roc_bounds(region)
            if isinstance(lower, str) or isinstance(upper, str):
                notes.append(f"{region}: stability requires the unit circle to lie inside the ROC.")
            elif (lower is None or lower < 1) and (upper is None or upper > 1):
                notes.append(f"{region}: BIBO stable because the ROC contains the unit circle.")
            else:
                notes.append(f"{region}: not BIBO stable because the ROC excludes the unit circle.")
        return notes
