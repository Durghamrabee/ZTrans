from __future__ import annotations

from matplotlib.figure import Figure


def create_sequence_figure(samples: list[tuple[int, complex | float]], title: str = "Sequence Plot") -> Figure:
    figure = Figure(figsize=(5, 3.6), facecolor="#171d2b")
    axes = figure.add_subplot(111)
    axes.set_facecolor("#171d2b")
    if samples:
        x_values = [item[0] for item in samples]
        y_values = [float(item[1].real if isinstance(item[1], complex) else item[1]) for item in samples]
        markerline, stemlines, baseline = axes.stem(x_values, y_values, basefmt=" ", linefmt="#61d7b4", markerfmt="o")
        markerline.set_markerfacecolor("#61d7b4")
        markerline.set_markeredgecolor("#61d7b4")
        stemlines.set_color("#61d7b4")
    axes.axhline(0.0, color="#56637a", linewidth=0.8)
    axes.set_title(title, color="#e8eef9")
    axes.set_xlabel("n", color="#d8dfec")
    axes.set_ylabel("Amplitude", color="#d8dfec")
    axes.grid(True, alpha=0.25)
    axes.tick_params(colors="#d8dfec")
    figure.tight_layout()
    return figure

