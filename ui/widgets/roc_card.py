from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ui.widgets.math_view import MathView


class RocCard(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CardFrame")
        layout = QVBoxLayout(self)
        title = QLabel("Region of Convergence")
        title.setObjectName("SectionLabel")
        self.roc_label = MathView()
        self.explanation = MathView()
        layout.addWidget(title)
        layout.addWidget(self.roc_label)
        layout.addWidget(self.explanation)

    def set_content(self, roc: str, explanation: str) -> None:
        self.roc_label.set_math_text(roc)
        self.explanation.set_math_text(explanation)
