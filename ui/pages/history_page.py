from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from core.models import HistoryEntry
from ui.widgets.history_list import HistoryList
from ui.widgets.math_view import MathView


class HistoryPage(QWidget):
    reopen_requested = Signal(object)
    favorite_requested = Signal(object)

    def __init__(self, title: str = "History", parent=None) -> None:
        super().__init__(parent)
        self.entries: list[HistoryEntry] = []
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.list_widget = HistoryList()
        self.preview = MathView()
        self.list_widget.currentItemChanged.connect(self._update_preview)
        row.addWidget(self.list_widget, 1)
        row.addWidget(self.preview, 2)
        button_row = QHBoxLayout()
        self.reopen_button = QPushButton("Reopen")
        self.favorite_button = QPushButton("Add to Favorites")
        self.reopen_button.clicked.connect(self._reopen_selected)
        self.favorite_button.clicked.connect(self._favorite_selected)
        button_row.addWidget(self.reopen_button)
        button_row.addWidget(self.favorite_button)
        layout.addLayout(row)
        layout.addLayout(button_row)

    def set_entries(self, entries: list[HistoryEntry]) -> None:
        self.entries = entries
        self.list_widget.set_entries(entries)
        self._update_preview()

    def _update_preview(self) -> None:
        entry = self.list_widget.selected_entry()
        if entry is None:
            self.preview.set_math_text("No history selected.")
            return
        self.preview.set_math_text(
            "\n".join(
                [
                    entry.title,
                    "",
                    f"Mode: {entry.mode}",
                    f"Input: {entry.input_expression}",
                    f"Result: {entry.result_expression}",
                    f"ROC: {entry.roc}",
                    f"Timestamp: {entry.timestamp}",
                    "",
                    entry.notes,
                ]
            )
        )

    def _reopen_selected(self) -> None:
        entry = self.list_widget.selected_entry()
        if entry is not None:
            self.reopen_requested.emit(entry)

    def _favorite_selected(self) -> None:
        entry = self.list_widget.selected_entry()
        if entry is not None:
            self.favorite_requested.emit(entry)
