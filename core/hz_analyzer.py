from __future__ import annotations

from math import pi as math_pi

import numpy as np
from sympy import E, I, N, simplify

from core.inverse_solver import InverseZSolver
from core.models import HzAnalysisResult
from core.normalizer import to_display_string
from core.parser import parse_expression, z
from core.roc_engine import RocEngine


class HzAnalyzer:
    def __init__(self, roc_engine: RocEngine | None = None, inverse_solver: InverseZSolver | None = None) -> None:
        self.roc_engine = roc_engine or RocEngine()
        self.inverse_solver = inverse_solver

    def analyze(self, expression_text: str, roc: str = "") -> HzAnalysisResult:
        expr = simplify(parse_expression(expression_text))
        poles, zeros = self.roc_engine.poles_and_zeros(expr)
        possible_roc = [roc] if roc else self.roc_engine.possible_inverse_rocs(expr)

        causality_notes = self._causality_notes(possible_roc)
        stability_notes = self._stability_notes(poles, possible_roc)
        magnitude_summary, phase_summary = self._frequency_summary(expr)
        filter_notes = self._filter_notes(expr, poles, zeros)
        impulse_response = ""
        if self.inverse_solver is not None:
            try:
                target_roc = roc or next((item for item in possible_roc if item.startswith("|z| >")), possible_roc[0])
                impulse_response = self.inverse_solver.solve(expression_text, target_roc, derivation_style="result_only").result_expression
            except Exception:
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

    def _filter_notes(self, expr, poles, zeros) -> list[str]:
        notes: list[str] = []
        if len(poles) == 0:
            notes.append("No finite poles were detected, suggesting an FIR-like or finite response form.")
        else:
            notes.append("Finite poles indicate an IIR-style rational transfer function.")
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

    def _stability_notes(self, poles: list[str], possible_roc: list[str]) -> list[str]:
        notes = []
        if not poles:
            notes.append("No finite poles means the unit circle is admissible.")
            return notes
        try:
            radii = [abs(complex(parse_expression(pole).evalf())) for pole in poles]
            inside = all(radius < 1 for radius in radii)
            if inside and any(item.startswith("|z| >") for item in possible_roc):
                notes.append("If the ROC is outside the outermost pole, the system can be causal and BIBO stable.")
            elif any("|z| < 1" in item or "< |z| <" in item for item in possible_roc):
                notes.append("Stability depends on whether the unit circle lies inside the chosen ROC.")
            else:
                notes.append("The unit circle must be checked against the ROC for stability.")
        except Exception:
            notes.append("Stability could not be determined symbolically for all pole parameters.")
        return notes

