from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from core.models import HistoryEntry
from plotting.frequency_response_plot import create_frequency_response_figure
from plotting.pole_zero_plot import create_pole_zero_figure
from plotting.roc_plot import create_roc_figure
from ui.pages.solve_page import DERIVATION_STYLES
from ui.widgets.notification_banner import NotificationBanner
from ui.widgets.result_card import ResultTabsWidget


class HzAnalysisPage(QWidget):
    result_ready = Signal(object)
    message = Signal(str)

    def __init__(self, services, parent=None) -> None:
        super().__init__(parent)
        self.services = services
        self.last_result = None

        layout = QVBoxLayout(self)
        title = QLabel("H(z) Analysis Mode")
        title.setObjectName("TitleLabel")
        self.banner = NotificationBanner()
        self.banner.show_message("Analyze poles, zeros, possible ROCs, impulse response, and unit-circle behavior of a transfer function.", "info")
        form = QFormLayout()
        self.expression_edit = QLineEdit("(z-0.5)/(z^2-1.2*z+0.32)")
        self.roc_edit = QLineEdit("|z| > 0.8")
        form.addRow("H(z)", self.expression_edit)
        form.addRow("Optional ROC", self.roc_edit)
        self.style_combo = QComboBox()
        for label, value in DERIVATION_STYLES:
            self.style_combo.addItem(label, value)
        self.style_combo.setCurrentIndex(self.style_combo.findData("exam_steps"))
        form.addRow("Derivation Style", self.style_combo)
        analyze_button = QPushButton("Analyze H(z)")
        analyze_button.clicked.connect(self.analyze)
        self.results = ResultTabsWidget()

        layout.addWidget(title)
        layout.addWidget(self.banner)
        layout.addLayout(form)
        layout.addWidget(analyze_button)
        layout.addWidget(self.results, 1)

    def analyze(self) -> None:
        try:
            result = self.services["hz_analyzer"].analyze(self.expression_edit.text(), self.roc_edit.text(), self.style_combo.currentData())
            self.last_result = result
            notes = result.causality_notes + result.stability_notes + result.filter_notes
            self.results.set_text("Input", f"H(z) = {result.expression}")
            self.results.set_text(
                "Final Answer",
                "\n".join(
                    [
                        f"Simplified H(z): {result.simplified_expression}",
                        f"Poles: {', '.join(result.poles) if result.poles else 'None'}",
                        f"Zeros: {', '.join(result.zeros) if result.zeros else 'None'}",
                        f"Impulse Response: {result.impulse_response}",
                    ]
                ),
            )
            self.results.set_steps(result.worked_steps)
            self.results.set_text("ROC", "\n".join(result.possible_roc))
            self.results.set_text("Notes", "\n".join(notes))
            self.results.set_text("Verification", result.magnitude_summary + "\n" + result.phase_summary)
            self.results.set_text("Alternatives", "Filter interpretation depends on the selected ROC and desired realization.")
            self.results.set_figure("Pole-Zero Plot", create_pole_zero_figure(result.poles, result.zeros))
            if result.possible_roc:
                self.results.set_figure("ROC Plot", create_roc_figure(result.possible_roc[0], result.poles, result.zeros))
            self.results.set_figure("Frequency Response", create_frequency_response_figure(self.expression_edit.text(), phase=False))
            self.results.set_figure("Phase Response", create_frequency_response_figure(self.expression_edit.text(), phase=True))
            self.banner.show_message("H(z) analysis completed.", "success")
            self.message.emit("H(z) analysis completed.")
            self.result_ready.emit(
                {
                    "title": "H(z) Analysis",
                    "mode": "hz_analysis",
                    "entry": HistoryEntry(
                        title="H(z) Analysis",
                        mode="hz_analysis",
                        input_expression=result.expression,
                        result_expression=result.simplified_expression,
                        roc=result.possible_roc[0] if result.possible_roc else "",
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
        self.expression_edit.setText(example.input_expression)
        self.roc_edit.setText(example.roc)
