from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure

from core.parser import parse_expression


def create_pole_zero_figure(poles: list[str], zeros: list[str], title: str = "Pole-Zero Plot") -> Figure:
    figure = Figure(figsize=(5, 4), facecolor="#171d2b")
    axes = figure.add_subplot(111)
    axes.set_facecolor("#171d2b")
    theta = np.linspace(0, 2 * np.pi, 512)
    axes.plot(np.cos(theta), np.sin(theta), linestyle="--", color="#98a7c2", linewidth=1.0, label="Unit circle")

    pole_points = _complex_points(poles)
    zero_points = _complex_points(zeros)
    if zero_points:
        axes.scatter([point.real for point in zero_points], [point.imag for point in zero_points], marker="o", s=90, facecolors="none", edgecolors="#61d7b4", linewidths=2.0, label="Zeros")
    if pole_points:
        axes.scatter([point.real for point in pole_points], [point.imag for point in pole_points], marker="x", s=90, color="#ff8a8a", linewidths=2.0, label="Poles")

    axes.axhline(0.0, color="#56637a", linewidth=0.8)
    axes.axvline(0.0, color="#56637a", linewidth=0.8)
    axes.set_title(title, color="#e8eef9")
    axes.set_xlabel("Real", color="#d8dfec")
    axes.set_ylabel("Imaginary", color="#d8dfec")
    axes.grid(True, alpha=0.25)
    axes.set_aspect("equal", adjustable="box")
    axes.tick_params(colors="#d8dfec")
    axes.legend(facecolor="#171d2b", edgecolor="#273147", labelcolor="#e8eef9")
    figure.tight_layout()
    return figure


def _complex_points(items: list[str]) -> list[complex]:
    points: list[complex] = []
    for item in items:
        try:
            points.append(complex(parse_expression(item).evalf()))
        except Exception:
            continue
    return points

