from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


class PlotCanvas(FigureCanvasQTAgg):
    def __init__(self, figure: Figure | None = None, parent=None) -> None:
        self.figure_ref = figure or Figure(figsize=(5, 4))
        super().__init__(self.figure_ref)
        self.setParent(parent)

    def set_figure(self, figure: Figure) -> None:
        self.figure_ref = figure
        self.figure = figure
        self.draw()

    def current_figure(self) -> Figure:
        return self.figure_ref

