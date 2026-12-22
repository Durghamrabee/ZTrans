from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from core.models import HistoryEntry
from plotting.pole_zero_plot import create_pole_zero_figure
from plotting.roc_plot import create_roc_figure
from plotting.sequence_plot import create_sequence_figure
from ui.pages.solve_page import DERIVATION_STYLES
from ui.widgets.formula_input import FormulaInput
from ui.widgets.notification_banner import NotificationBanner
from ui.widgets.result_card import ResultTabsWidget


class InversePage(QWidget):
    result_ready = Signal(object)
    message = Signal(str)

    def __init__(self, services, parent=None) -> None:
        super().__init__(parent)
        self.services = services
        self.last_result = None

        layout = QVBoxLayout(self)
        title = QLabel("Inverse Z-Transform Solver")
        title.setObjectName("TitleLabel")
        self.banner = NotificationBanner()
        self.banner.show_message("Provide X(z) and optionally an ROC. Without an ROC the page lists all valid inverse cases.", "info")
        self.input_box = FormulaInput("X(z)", services["localization"].get("inverse.placeholder"))
        self.input_box.submitted.connect(self.solve)

        controls = QHBoxLayout()
        form = QFormLayout()
        self.roc_edit = QLineEdit()
        self.roc_edit.setPlaceholderText("Optional ROC, e.g. |z| > |a|")
        self.style_combo = QComboBox()
        for label, value in DERIVATION_STYLES:
            self.style_combo.addItem(label, value)
        self.style_combo.setCurrentIndex(self.style_combo.findData("exam_steps"))
        form.addRow("ROC", self.roc_edit)
        form.addRow("Derivation Style", self.style_combo)
        controls.addLayout(form)
        controls.addStretch(1)
        self.results = ResultTabsWidget()

        layout.addWidget(title)
        layout.addWidget(self.banner)
        layout.addWidget(self.input_box)
        layout.addLayout(controls)
        layout.addWidget(self.results, 1)

    def solve(self) -> None:
        try:
            result = self.services["inverse_solver"].solve(
                self.input_box.text(),
                roc=self.roc_edit.text(),
                derivation_style=self.style_combo.currentData(),
            )
            self.last_result = result
            self.results.set_text("Input", f"X(z) = {result.input_expression}")
            self.results.set_text("Final Answer", f"x[n] = {result.result_expression}\nROC: {result.roc}")
            self.results.set_steps(result.worked_steps)
            self.results.set_text("ROC", result.roc)
            self.results.set_text("Notes", "\n".join(result.notes))
            self.results.set_text("Verification", result.verification["summary"])
            self.results.set_text("Alternatives", "\n".join(result.alternative_forms))
            self.results.set_figure("Pole-Zero Plot", create_pole_zero_figure(result.poles, result.zeros))
            self.results.set_figure("Sequence Plot", create_sequence_figure(result.sequence_samples))
            self.results.set_figure("ROC Plot", create_roc_figure(result.roc, result.poles, result.zeros))
            if result.verification["status"] == "failed":
                self.banner.show_message(result.verification["summary"], "warning")
                self.message.emit("Check failed. Review the Verification tab.")
            else:
                self.banner.show_message("Inverse Z-transform solved successfully.", "success")
                self.message.emit("Inverse solve completed.")
            self.result_ready.emit(
                {
                    "title": "Inverse Z-transform",
                    "mode": "inverse",
                    "entry": HistoryEntry(
                        title="Inverse Z-transform",
                        mode="inverse",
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

    def load_example(self, example) -> None:
        self.input_box.set_text(example.input_expression)
        self.roc_edit.setText(example.roc)
        if example.input_type == "inverse":
            self.solve()

    def clear_problem(self) -> None:
        self.input_box.clear()
        self.roc_edit.clear()
        self.results.clear()
