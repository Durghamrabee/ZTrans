from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from core.models import HistoryEntry
from plotting.pole_zero_plot import create_pole_zero_figure
from plotting.sequence_plot import create_sequence_figure
from ui.pages.solve_page import DERIVATION_STYLES
from ui.widgets.notification_banner import NotificationBanner
from ui.widgets.result_card import ResultTabsWidget


class DifferenceEquationPage(QWidget):
    result_ready = Signal(object)
    message = Signal(str)

    def __init__(self, services, parent=None) -> None:
        super().__init__(parent)
        self.services = services
        self.last_result = None

        layout = QVBoxLayout(self)
        title = QLabel("Difference Equation Mode")
        title.setObjectName("TitleLabel")
        self.banner = NotificationBanner()
        self.banner.show_message("Example: y[n] - 0.5*y[n-1] = x[n] with input x[n] = u[n] and y[-1] = 0", "info")

        form = QFormLayout()
        self.equation_edit = QLineEdit("y[n] - 0.5*y[n-1] = x[n]")
        self.input_edit = QLineEdit("u[n]")
        self.initial_edit = QLineEdit("y[-1]=0")
        self.style_combo = QComboBox()
        for label, value in DERIVATION_STYLES:
            self.style_combo.addItem(label, value)
        self.style_combo.setCurrentIndex(self.style_combo.findData("exam_steps"))
        form.addRow("Equation", self.equation_edit)
        form.addRow("Input x[n]", self.input_edit)
        form.addRow("Initial Conditions", self.initial_edit)
        form.addRow("Derivation Style", self.style_combo)
        layout.addWidget(title)
        layout.addWidget(self.banner)
        layout.addLayout(form)
        solve_button = QPushButton("Solve Difference Equation")
        solve_button.clicked.connect(self.solve)
        layout.addWidget(solve_button)
        self.results = ResultTabsWidget()
        layout.addWidget(self.results, 1)

    def solve(self) -> None:
        try:
            result = self.services["difference_solver"].solve(
                self.equation_edit.text(),
                self.input_edit.text(),
                initial_conditions=self._parse_initial_conditions(self.initial_edit.text()),
                derivation_style=self.style_combo.currentData(),
            )
            self.last_result = result
            poles, zeros = self.services["roc_engine"].poles_and_zeros(self.services["parser"](result.y_of_z))
            self.results.set_text("Input", f"Equation: {result.equation}\nInput: {result.input_expression}")
            self.results.set_text("Final Answer", f"Y(z) = {result.y_of_z}\n\ny[n] = {result.output_expression}")
            self.results.set_steps(result.worked_steps)
            self.results.set_text("ROC", result.roc)
            self.results.set_text("Notes", "\n".join(result.notes))
            self.results.set_text("Verification", result.verification["summary"])
            self.results.set_text("Alternatives", result.transformed_equation)
            self.results.set_figure("Pole-Zero Plot", create_pole_zero_figure(poles, zeros))
            self.results.set_figure("Sequence Plot", create_sequence_figure(result.sequence_samples))
            if result.verification["status"] == "failed":
                self.banner.show_message(result.verification["summary"], "warning")
                self.message.emit("Check failed. Review the Verification tab.")
            else:
                self.banner.show_message("Difference equation solved successfully.", "success")
                self.message.emit("Difference equation solved.")
            self.result_ready.emit(
                {
                    "title": "Difference Equation",
                    "mode": "difference_equation",
                    "entry": HistoryEntry(
                        title="Difference Equation",
                        mode="difference_equation",
                        input_expression=result.equation,
                        result_expression=result.output_expression,
                        roc=result.roc,
                        timestamp=f"{datetime.now():%Y-%m-%d %H:%M}",
                    ),
                    "result": result,
                    "figures": self.results.get_figures(),
                }
            )
        except Exception as exc:
            self.banner.show_message(str(exc), "error")
            self.message.emit(str(exc))

    def _parse_initial_conditions(self, text: str) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for item in [chunk.strip() for chunk in text.split(",") if chunk.strip()]:
            if "=" in item:
                key, value = item.split("=", maxsplit=1)
                mapping[key.strip()] = value.strip()
        return mapping

    def load_example(self, example) -> None:
        self.equation_edit.setText(example.input_expression)

