from __future__ import annotations

from plotting.sequence_plot import create_sequence_figure


def create_step_response_figure(samples: list[tuple[int, complex | float]]):
    return create_sequence_figure(samples, title="Step Response")

