from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import QFrame, QLabel, QTabWidget, QVBoxLayout, QWidget

from core.derivation_engine import WorkedStep
from ui.widgets.math_view import MathView
from ui.widgets.plot_canvas import PlotCanvas
from ui.widgets.steps_view import StepsView


class ResultCard(QFrame):
    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CardFrame")
        layout = QVBoxLayout(self)
        label = QLabel(title)
        label.setObjectName("SectionLabel")
        self.body = MathView()
        layout.addWidget(label)
        layout.addWidget(self.body)

    def set_text(self, text: str) -> None:
        self.body.set_math_text(text)


class ResultTabsWidget(QWidget):
    TEXT_TABS = ["Input", "Final Answer", "ROC", "Notes", "Verification", "Alternatives"]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.tab_widget = QTabWidget()
        self.text_widgets: dict[str, QWidget] = {}
        self.plot_widgets: dict[str, PlotCanvas] = {}
        self.steps_widget = StepsView()
        self.figures: dict[str, Any] = {}

        layout = QVBoxLayout(self)
        layout.addWidget(self.tab_widget)

        self._add_math_tab("Input")
        self._add_math_tab("Final Answer")
        self._add_steps_tab()
        self._add_math_tab("ROC")
        self._add_plot_tab("Pole-Zero Plot")
        self._add_plot_tab("Sequence Plot")
        self._add_math_tab("Notes")
        self._add_math_tab("Verification")
        self._add_math_tab("Alternatives")

    def clear(self) -> None:
        for widget in self.text_widgets.values():
            widget.clear()
        self.steps_widget.clear()
        for canvas in self.plot_widgets.values():
            canvas.set_figure(canvas.current_figure())
        self.figures.clear()

    def set_text(self, tab_name: str, text: str) -> None:
        widget = self.text_widgets.get(tab_name)
        if widget is None:
            self._add_math_tab(tab_name)
            widget = self.text_widgets[tab_name]
        if hasattr(widget, "set_math_text"):
            widget.set_math_text(text)

    def set_steps(self, steps: list[WorkedStep]) -> None:
        self.steps_widget.set_steps(steps)
        self.tab_widget.setTabVisible(self.tab_widget.indexOf(self.steps_widget), bool(steps))
        self.tab_widget.setCurrentWidget(self.steps_widget if steps else self.text_widgets["Final Answer"])
        self.steps_widget.verticalScrollBar().setValue(0)

    def set_figure(self, tab_name: str, figure) -> None:
        canvas = self.plot_widgets.get(tab_name)
        if canvas is None:
            self._add_plot_tab(tab_name)
            canvas = self.plot_widgets[tab_name]
        canvas.set_figure(figure)
        self.figures[tab_name] = figure

    def get_figures(self) -> dict[str, Any]:
        return dict(self.figures)

    def _add_math_tab(self, name: str) -> None:
        widget = MathView()
        self.text_widgets[name] = widget
        self.tab_widget.addTab(widget, name)

    def _add_plot_tab(self, name: str) -> None:
        canvas = PlotCanvas()
        self.plot_widgets[name] = canvas
        self.tab_widget.addTab(canvas, name)

    def _add_steps_tab(self) -> None:
        self.tab_widget.addTab(self.steps_widget, "Steps")
