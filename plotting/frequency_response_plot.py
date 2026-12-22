from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure
from sympy import E, I, N

from core.parser import parse_expression, z


def create_frequency_response_figure(expression_text: str, phase: bool = False) -> Figure:
    expr = parse_expression(expression_text)
    omegas = np.linspace(0.0, np.pi, 512)
    values = np.array([complex(N(expr.subs(z, E ** (I * omega)))) for omega in omegas], dtype=complex)
    series = np.angle(values) if phase else np.abs(values)

    figure = Figure(figsize=(5, 3.6), facecolor="#171d2b")
    axes = figure.add_subplot(111)
    axes.set_facecolor("#171d2b")
    axes.plot(omegas, series, color="#2f7cf6", linewidth=1.8)
    axes.set_title("Phase Response" if phase else "Magnitude Response", color="#e8eef9")
    axes.set_xlabel("ω (rad/sample)", color="#d8dfec")
    axes.set_ylabel("∠H(e^jω)" if phase else "|H(e^jω)|", color="#d8dfec")
    axes.grid(True, alpha=0.25)
    axes.tick_params(colors="#d8dfec")
    figure.tight_layout()
    return figure

