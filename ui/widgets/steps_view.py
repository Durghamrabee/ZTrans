from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.derivation_engine import WorkedStep
from ui.widgets.math_view import MathView
from utils.math_formatting import render_formula_pixmap


class StepsView(MathView):
    def set_steps(self, steps: list[WorkedStep]) -> None:
        self.clear()
        for index, step in enumerate(steps, start=1):
            self._add_step_card(index, step)

        self._refresh_formula_sizes()

    def _refresh_formula_sizes(self) -> None:
        # Leave room for the number badge and scale down the print-resolution artwork.
        available = max(self.viewport().width() - 170, 120)
        for label, source in self._formula_labels:
            width = min(available, max(1, round(source.width() * 0.4)))
            label.setPixmap(source.scaledToWidth(width, Qt.SmoothTransformation))

    def _add_step_card(self, index: int, step: WorkedStep) -> None:
        card = QFrame()
        card.setObjectName("DerivationCard")
        card.setStyleSheet(
            "QFrame#DerivationCard { background:#fffdf8; border:1px solid #d8d8e2; border-radius:16px; }"
        )
        layout = QHBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        badge = QLabel(str(index))
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedSize(40, 40)
        badge.setStyleSheet(
            "background:#4d78d7; color:white; border:none; border-radius:20px;"
            "font: 700 17px 'Segoe UI';"
        )
        layout.addWidget(badge, 0, Qt.AlignTop)

        body = QWidget()
        body.setStyleSheet("background:transparent; border:none;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(10)

        text_label = QLabel(step.explanation)
        text_label.setWordWrap(True)
        text_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        text_label.setTextFormat(Qt.PlainText)
        text_label.setStyleSheet(
            "color:#25324a; background:transparent; border:none;"
            "font-size:16px;"
        )
        body_layout.addWidget(text_label)

        if step.equation:
            formula = QLabel()
            formula.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            formula.setAlignment(Qt.AlignCenter)
            formula.setStyleSheet("background:#faf7ef; color:#25324a; border-radius:10px; padding:10px;")
            try:
                pixmap = render_formula_pixmap(step.latex, font_size=21) if step.latex else None
            except (ValueError, RuntimeError):
                pixmap = None
            if pixmap is None or pixmap.isNull():
                formula.setTextFormat(Qt.PlainText)
                formula.setWordWrap(True)
                formula.setText(step.equation)
            else:
                self._formula_labels.append((formula, pixmap))
            body_layout.addWidget(formula)

        divider = QFrame()
        divider.setFixedHeight(3)
        divider.setStyleSheet("background:#7ca0f2; border:none; border-radius:1px;")
        body_layout.addWidget(divider)

        layout.addWidget(body, 1)
        self._insert_block(card)
