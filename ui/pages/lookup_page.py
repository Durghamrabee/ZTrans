from __future__ import annotations

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QHBoxLayout, QVBoxLayout, QWidget

from core.models import TransformPair
from ui.widgets.pair_card import PairCard
from ui.widgets.search_bar import SearchBar


class LookupPage(QWidget):
    def __init__(self, pairs_loader, parent=None) -> None:
        super().__init__(parent)
        self.pairs_loader = pairs_loader
        self._pairs = self.pairs_loader.load()

        layout = QVBoxLayout(self)
        self.search_bar = SearchBar("Search transform pairs")
        self.search_bar.search_changed.connect(self._filter_pairs)
        layout.addWidget(self.search_bar)

        row = QHBoxLayout()
        self.list_widget = QListWidget()
        self.detail_card = PairCard()
        self.list_widget.currentItemChanged.connect(self._show_selected)
        row.addWidget(self.list_widget, 1)
        row.addWidget(self.detail_card, 2)
        layout.addLayout(row)
        self._populate(self._pairs)

    def _populate(self, pairs: list[TransformPair]) -> None:
        self.list_widget.clear()
        for pair in pairs:
            item = QListWidgetItem(pair.title)
            item.setData(256, pair)
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)
        else:
            self.detail_card.set_pair(None)

    def _filter_pairs(self, query: str) -> None:
        self._populate(self.pairs_loader.search(query))

    def _show_selected(self) -> None:
        item = self.list_widget.currentItem()
        pair = item.data(256) if item else None
        self.detail_card.set_pair(pair)

