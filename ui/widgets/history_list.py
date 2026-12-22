from __future__ import annotations

from PySide6.QtWidgets import QListWidget, QListWidgetItem

from core.models import HistoryEntry


class HistoryList(QListWidget):
    def set_entries(self, entries: list[HistoryEntry]) -> None:
        self.clear()
        for entry in entries:
            item = QListWidgetItem(f"[{entry.mode}] {entry.title} | {entry.result_expression} | {entry.timestamp}")
            item.setData(256, entry)
            self.addItem(item)

    def selected_entry(self) -> HistoryEntry | None:
        item = self.currentItem()
        return item.data(256) if item else None

