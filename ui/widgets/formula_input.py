from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout


class FormulaInput(QFrame):
    submitted = Signal()

    def __init__(self, title: str, placeholder: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CardFrame")
        self._build_ui(title, placeholder)

    def _build_ui(self, title: str, placeholder: str) -> None:
        layout = QVBoxLayout(self)
        title_label = QLabel(title)
        title_label.setObjectName("SectionLabel")
        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.returnPressed.connect(self.submitted.emit)

        button_row = QHBoxLayout()
        self.clear_button = QPushButton("Clear")
        self.solve_button = QPushButton("Solve")
        self.clear_button.clicked.connect(self.line_edit.clear)
        self.solve_button.clicked.connect(self.submitted.emit)
        button_row.addWidget(self.clear_button)
        button_row.addStretch(1)
        button_row.addWidget(self.solve_button)

        layout.addWidget(title_label)
        layout.addWidget(self.line_edit)
        layout.addLayout(button_row)

    def text(self) -> str:
        return self.line_edit.text()

    def set_text(self, value: str) -> None:
        self.line_edit.setText(value)

    def clear(self) -> None:
        self.line_edit.clear()

