from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from core.models import TransformPair
from ui.widgets.math_view import MathView


class PairCard(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CardFrame")
        layout = QVBoxLayout(self)
        self.title_label = QLabel("Transform Pair")
        self.title_label.setObjectName("SectionLabel")
        self.browser = MathView()
        layout.addWidget(self.title_label)
        layout.addWidget(self.browser)

    def set_pair(self, pair: TransformPair | None) -> None:
        if pair is None:
            self.title_label.setText("Transform Pair")
            self.browser.set_math_text("Select a transform pair to inspect its details.")
            return
        self.title_label.setText(pair.title)
        body = [
            f"ID: {pair.id}",
            f"Time Sequence: {pair.time_expression}",
            f"Z-Transform: {pair.z_expression}",
            f"ROC: {pair.roc}",
            f"Class: {pair.class_type}",
            f"Aliases: {', '.join(pair.aliases) if pair.aliases else '-'}",
            f"Tags: {', '.join(pair.tags) if pair.tags else '-'}",
            "",
            pair.explanation,
            "",
            f"Notes: {pair.notes}",
        ]
        self.browser.set_math_text("\n".join(body))
