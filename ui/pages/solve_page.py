from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from core.models import HistoryEntry
from plotting.pole_zero_plot import create_pole_zero_figure
from plotting.roc_plot import create_roc_figure
from plotting.sequence_plot import create_sequence_figure
from ui.widgets.formula_input import FormulaInput
from ui.widgets.notification_banner import NotificationBanner
from ui.widgets.result_card import ResultTabsWidget


DERIVATION_STYLES = [
    ("Result Only", "result_only"),
    ("Exam Steps", "exam_steps"),
    ("Book Derivation", "book_derivation"),
]


class SolvePage(QWidget):
    result_ready = Signal(object)
    message = Signal(str)

    def __init__(self, services, title: str = "Forward Z-Transform Solver", parent=None) -> None:
        super().__init__(parent)
        self.services = services
        self.last_result = None
        layout = QVBoxLayout(self)

        heading = QLabel(title)
        heading.setObjectName("TitleLabel")
        self.banner = NotificationBanner()
        self.banner.show_message("Try shift(u[n], 2), reverse(u[n]), n^2*u[n] or conv(u[n], u[n]). See Examples for more.", "info")
        self.formula_input = FormulaInput("x[n]", services["localization"].get("solve.placeholder"))
        self.formula_input.submitted.connect(self.solve)

        control_row = QHBoxLayout()
        form_layout = QFormLayout()
        self.style_combo = QComboBox()
        for label, value in DERIVATION_STYLES:
            self.style_combo.addItem(label, value)
        self.style_combo.setCurrentIndex(self.style_combo.findData("exam_steps"))
        form_layout.addRow("Derivation Style", self.style_combo)
        control_row.addLayout(form_layout)
        self.copy_button = QPushButton("Copy Result")
        self.copy_button.clicked.connect(self.copy_result)
        control_row.addStretch(1)
        control_row.addWidget(self.copy_button)

        self.results = ResultTabsWidget()

        layout.addWidget(heading)
        layout.addWidget(self.banner)
        layout.addWidget(self.formula_input)
        layout.addLayout(control_row)
        layout.addWidget(self.results, 1)

    def solve(self) -> None:
        expression = self.formula_input.text()
        if not expression.strip():
            self.banner.show_message("Enter a sequence before solving.", "warning")
            return
        try:
            style = self.style_combo.currentData()
            result = self.services["forward_solver"].solve(expression, derivation_style=style)
            self.last_result = result
            self._populate_result(result, result.verification["summary"])
            if result.verification["status"] == "failed":
                self.banner.show_message(result.verification["summary"], "warning")
                self.message.emit("Check failed. Review the Verification tab.")
            else:
                self.banner.show_message("Forward Z-transform solved successfully.", "success")
                self.message.emit("Forward solve completed.")
            self.result_ready.emit(
                {
                    "title": "Forward Z-transform",
                    "mode": "forward",
                    "entry": HistoryEntry(
                        title=result.recognized_signal,
                        mode="forward",
                        input_expression=result.input_expression,
                        result_expression=result.result_expression,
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

    def _populate_result(self, result, verification_text: str) -> None:
        self.results.set_text("Input", f"Input: {result.input_expression}\nRecognized: {result.recognized_signal}\nNormalized: {result.normalized_input}")
        answer = f"X(z) = {result.result_expression}\nROC: {result.roc}"
        if "time_expression" in result.metadata:
            answer += "\ny[n] = " + result.metadata["time_expression"]
        self.results.set_text("Final Answer", answer)
        self.results.set_steps(result.worked_steps)
        self.results.set_text("ROC", f"{result.roc}\n\nClass: {result.class_type}")
        self.results.set_text("Notes", "\n".join(result.notes))
        self.results.set_text("Verification", verification_text)
        self.results.set_text("Alternatives", "\n".join(result.alternative_forms))
        self.results.set_figure("Pole-Zero Plot", create_pole_zero_figure(result.poles, result.zeros))
        self.results.set_figure("Sequence Plot", create_sequence_figure(result.sequence_samples))
        self.results.set_figure("ROC Plot", create_roc_figure(result.roc, result.poles, result.zeros))

    def copy_result(self) -> None:
        if self.last_result is not None:
            self.services["app"].clipboard().setText(self.last_result.result_expression)

    def load_example(self, example) -> None:
        self.formula_input.set_text(example.input_expression)
        if example.input_type == "forward":
            self.solve()

    def clear_problem(self) -> None:
        self.formula_input.clear()
        self.results.clear()
