from __future__ import annotations

import re

import numpy as np
from matplotlib.figure import Figure


def create_roc_figure(roc: str, poles: list[str] | None = None, zeros: list[str] | None = None) -> Figure:
    figure = Figure(figsize=(5, 4), facecolor="#171d2b")
    axes = figure.add_subplot(111)
    axes.set_facecolor("#171d2b")
    theta = np.linspace(0, 2 * np.pi, 512)
    radius = 3.0
    axes.plot(np.cos(theta), np.sin(theta), linestyle="--", color="#98a7c2", linewidth=1.0)
    axes.set_xlim(-radius, radius)
    axes.set_ylim(-radius, radius)
    axes.axhline(0.0, color="#56637a", linewidth=0.8)
    axes.axvline(0.0, color="#56637a", linewidth=0.8)
    axes.set_aspect("equal", adjustable="box")
    axes.set_title("ROC on z-Plane", color="#e8eef9")
    axes.grid(True, alpha=0.25)
    axes.tick_params(colors="#d8dfec")

    parsed = _numeric_roc(roc)
    if parsed[0] == "outside":
        inner = parsed[1]
        ring = plt_ring(theta, inner, radius)
        axes.fill(ring[0], ring[1], color="#2f7cf6", alpha=0.18)
    elif parsed[0] == "inside":
        outer = parsed[1]
        disk = outer * np.vstack((np.cos(theta), np.sin(theta)))
        axes.fill(disk[0], disk[1], color="#2f7cf6", alpha=0.18)
    elif parsed[0] == "annulus":
        inner, outer = parsed[1], parsed[2]
        ring = plt_ring(theta, inner, outer)
        axes.fill(ring[0], ring[1], color="#2f7cf6", alpha=0.18)
    else:
        axes.text(0.0, 0.0, roc, ha="center", va="center", color="#e8eef9", wrap=True)

    if parsed[0] != "text":
        axes.text(0.03, 0.96, roc, transform=axes.transAxes, color="#e8eef9", va="top")
    figure.tight_layout()
    return figure


def _numeric_roc(roc: str):
    roc = roc.strip()
    outside = re.fullmatch(r"\|z\|\s*>\s*([0-9.]+)", roc)
    inside = re.fullmatch(r"\|z\|\s*<\s*([0-9.]+)", roc)
    annulus = re.fullmatch(r"([0-9.]+)\s*<\s*\|z\|\s*<\s*([0-9.]+)", roc)
    if outside:
        return ("outside", float(outside.group(1)))
    if inside:
        return ("inside", float(inside.group(1)))
    if annulus:
        return ("annulus", float(annulus.group(1)), float(annulus.group(2)))
    if roc == "all z":
        return ("outside", 0.0)
    return ("text",)


def plt_ring(theta, inner: float, outer: float):
    outer_x = outer * np.cos(theta)
    outer_y = outer * np.sin(theta)
    inner_x = inner * np.cos(theta[::-1])
    inner_y = inner * np.sin(theta[::-1])
    return np.concatenate([outer_x, inner_x]), np.concatenate([outer_y, inner_y])

