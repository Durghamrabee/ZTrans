from __future__ import annotations

from PySide6.QtWidgets import QFormLayout, QFrame


class ParameterEditor(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CardFrame")
        self.form_layout = QFormLayout(self)

    def add_row(self, label: str, widget) -> None:
        self.form_layout.addRow(label, widget)

