from __future__ import annotations

from ui.pages.history_page import HistoryPage


class FavoritesPage(HistoryPage):
    def __init__(self, parent=None) -> None:
        super().__init__(title="Favorites", parent=parent)
        self.favorite_button.setText("Keep Favorite")

