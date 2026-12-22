from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from app.constants import PAGE_IDS


PAGE_LABELS = {
    "home": "Home",
    "lookup": "Lookup Mode",
    "solve": "Solve Mode",
    "learn": "Learn Mode",
    "inverse": "Inverse Z",
    "pairs_browser": "Standard Pairs",
    "difference_equations": "Difference Equations",
    "hz_analysis": "H(z) Analysis",
    "practice": "Practice",
    "examples": "Examples",
    "history": "History",
    "favorites": "Favorites",
    "settings": "Settings",
}


class NavigationSidebar(QWidget):
    page_selected = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        for page_id in PAGE_IDS:
            item = QListWidgetItem(PAGE_LABELS.get(page_id, page_id.title()))
            item.setData(256, page_id)
            self.list_widget.addItem(item)
        self.list_widget.currentItemChanged.connect(self._emit_current)
        layout.addWidget(self.list_widget)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

    def _emit_current(self) -> None:
        item = self.list_widget.currentItem()
        if item is not None:
            self.page_selected.emit(item.data(256))

    def set_current_page(self, page_id: str) -> None:
        for index in range(self.list_widget.count()):
            item = self.list_widget.item(index)
            if item.data(256) == page_id:
                self.list_widget.setCurrentItem(item)
                return

