from __future__ import annotations

import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from utils.math_formatting import (
    format_inline_text,
    is_math_text,
    label_prefers_math,
    render_formula_pixmap,
    split_label_value,
    text_to_latex,
)


class MathView(QScrollArea):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setObjectName("MathView")

        self._paper = QWidget()
        self._paper.setObjectName("MathPaper")
        self._layout = QVBoxLayout(self._paper)
        self._layout.setContentsMargins(22, 22, 22, 22)
        self._layout.setSpacing(12)
        self._layout.addStretch(1)
        self.setWidget(self._paper)

        self._formula_labels: list[tuple[QLabel, object]] = []

        self.setStyleSheet(
            """
            QScrollArea#MathView {
                border: none;
                background: transparent;
            }
            QWidget#MathPaper {
                background: transparent;
            }
            """
        )

    def clear(self) -> None:
        self._formula_labels.clear()
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._layout.addStretch(1)

    def set_math_text(self, text: str) -> None:
        self.clear()
        lines = [line.rstrip() for line in text.splitlines()]
        if not any(line.strip() for line in lines):
            self._add_paragraph("No content available.")
            return

        for line in lines:
            stripped = line.strip()
            if not stripped:
                self._add_spacing(6)
                continue

            label_value = split_label_value(stripped)
            if label_value is not None:
                label, value = label_value
                if value and (label_prefers_math(label) or self._looks_like_equation(value)):
                    self._add_formula_card(value, label)
                else:
                    self._add_info_card(label, value or "-")
                continue

            if self._looks_like_equation(stripped):
                self._add_formula_card(stripped)
                continue

            self._add_paragraph(stripped)

        self._refresh_formula_sizes()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._refresh_formula_sizes()

    def _looks_like_equation(self, text: str) -> bool:
        if not is_math_text(text):
            return False
        if any(operator in text for operator in ("!=", ">=", "<=", "=", ">", "<")):
            return True
        if re.search(r"[A-Za-z]+\[[^\]]+\]", text):
            return True
        return len(text.split()) <= 6

    def _add_formula_card(self, expression: str, label: str | None = None) -> None:
        latex_text = text_to_latex(expression)
        try:
            pixmap = render_formula_pixmap(latex_text) if latex_text else None
        except ValueError:
            # Matplotlib supports a subset of LaTeX. Keep the result readable.
            pixmap = None
        if pixmap is None:
            if label:
                self._add_info_card(label, expression)
            else:
                self._add_paragraph(expression)
            return

        card = self._make_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(10)

        if label:
            layout.addWidget(self._make_eyebrow(label))

        formula_label = QLabel()
        formula_label.setAlignment(Qt.AlignCenter)
        formula_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        formula_label.setStyleSheet("background:#fffdfa; border:none; padding:8px 0;")
        formula_label.setProperty("base_pixmap", pixmap)
        self._formula_labels.append((formula_label, formula_label.property("base_pixmap")))
        layout.addWidget(formula_label)

        divider = QFrame()
        divider.setFixedHeight(3)
        divider.setStyleSheet("background:#4f7edc; border:none; border-radius:1px;")
        layout.addWidget(divider)

        self._insert_block(card)

    def _add_info_card(self, label: str, value: str) -> None:
        card = self._make_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)
        layout.addWidget(self._make_eyebrow(label))

        body = QLabel(format_inline_text(value))
        body.setWordWrap(True)
        body.setTextFormat(Qt.PlainText)
        body.setStyleSheet(
            "color:#25324a; background:transparent; border:none;"
            "font-size:16px;"
        )
        layout.addWidget(body)
        self._insert_block(card)

    def _add_paragraph(self, text: str) -> None:
        label = QLabel(format_inline_text(text))
        label.setWordWrap(True)
        label.setTextFormat(Qt.PlainText)
        label.setStyleSheet(
            "padding:10px 12px; color:#2f3c55; background:#f8f5ee;"
            "border:1px solid #d8d2c7; border-radius:12px;"
            "font-size:16px;"
        )
        self._insert_block(label)

    def _add_spacing(self, height: int) -> None:
        spacer = QWidget()
        spacer.setFixedHeight(height)
        spacer.setStyleSheet("background:transparent; border:none;")
        self._insert_block(spacer)

    def _make_card(self) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            "background:#fffdfa; border:1px solid #d9d8e5; border-radius:16px;"
        )
        return card

    def _make_eyebrow(self, label: str) -> QLabel:
        eyebrow = QLabel(label.upper())
        eyebrow.setStyleSheet(
            "color:#4f6cb7; background:transparent; border:none;"
            "font-size:11px; font-weight:700;"
        )
        return eyebrow

    def _insert_block(self, widget: QWidget) -> None:
        self._layout.insertWidget(max(self._layout.count() - 1, 0), widget)

    def _refresh_formula_sizes(self) -> None:
        available_width = max(self.viewport().width() - 72, 280)
        for label, base_pixmap in self._formula_labels:
            pixmap = base_pixmap
            if pixmap.width() > available_width:
                pixmap = base_pixmap.scaledToWidth(available_width, Qt.SmoothTransformation)
            label.setPixmap(pixmap)
