from __future__ import annotations

import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.widgets.math_view import MathView
from utils.math_formatting import format_inline_text, text_to_latex


class StepsView(MathView):
    def set_steps(self, steps: list[str]) -> None:
        self.clear()
        if not steps:
            self.set_math_text("No derivation steps available.")
            return

        for index, step in enumerate(steps, start=1):
            self._add_step_card(index, step.strip())

        self._refresh_formula_sizes()

    def _add_step_card(self, index: int, step: str) -> None:
        card = QFrame()
        card.setStyleSheet(
            "background:#fffdf8; border:1px solid #d8d8e2; border-radius:18px;"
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
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(10)

        text_label = QLabel(format_inline_text(step))
        text_label.setWordWrap(True)
        text_label.setTextFormat(Qt.PlainText)
        text_label.setStyleSheet(
            "color:#25324a; background:transparent; border:none;"
            "font-size:16px;"
        )
        body_layout.addWidget(text_label)

        formula_text = self._extract_formula_candidate(step)
        if formula_text:
            latex_text = text_to_latex(formula_text)
            if latex_text is not None:
                formula = QLabel()
                formula.setAlignment(Qt.AlignCenter)
                formula.setStyleSheet(
                    "background:#faf7ef; border:1px solid #e4dece; border-radius:14px; padding:10px;"
                )
                formula.setProperty("base_pixmap", self._render_formula_pixmap(latex_text))
                self._formula_labels.append((formula, formula.property("base_pixmap")))
                body_layout.addWidget(formula)

        divider = QFrame()
        divider.setFixedHeight(3)
        divider.setStyleSheet("background:#7ca0f2; border:none; border-radius:1px;")
        body_layout.addWidget(divider)

        layout.addWidget(body, 1)
        self._insert_block(card)

    def _extract_formula_candidate(self, step: str) -> str | None:
        normalized = step.rstrip(".")
        for pattern in (
            r"(X\(z\)\s*=\s*.+)",
            r"(Y\(z\)\s*=\s*.+)",
            r"(H\(z\)\s*=\s*.+)",
            r"(x\[[^\]]+\]\s*=\s*.+)",
            r"(y\[[^\]]+\]\s*=\s*.+)",
            r"(\|[^|]+\|\s*[<>]=?\s*.+)",
        ):
            match = re.search(pattern, normalized)
            if match:
                return match.group(1).strip()
        return None

    def _render_formula_pixmap(self, latex_text: str):
        from utils.math_formatting import render_formula_pixmap

        return render_formula_pixmap(latex_text, font_size=21)
