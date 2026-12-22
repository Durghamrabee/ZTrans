from __future__ import annotations

from ui.pages.solve_page import SolvePage


class LearnPage(SolvePage):
    def __init__(self, services, parent=None) -> None:
        super().__init__(services, title="Learn Mode", parent=parent)
        self.banner.show_message("Learn mode defaults to book-style derivations so you can inspect the mathematical narrative, not just the final result.", "info")
        for index in range(self.style_combo.count()):
            if self.style_combo.itemData(index) == "book_derivation":
                self.style_combo.setCurrentIndex(index)
                break

