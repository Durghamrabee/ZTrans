from __future__ import annotations

from PySide6.QtWidgets import QLabel


class NotificationBanner(QLabel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWordWrap(True)
        self.setStyleSheet("padding: 8px 12px; border-radius: 10px; background:#1d2435;")

    def show_message(self, text: str, level: str = "info") -> None:
        colors = {
            "info": "#1d2435",
            "success": "#14342d",
            "warning": "#3a2a12",
            "error": "#3f1820",
        }
        self.setStyleSheet(f"padding: 8px 12px; border-radius: 10px; background:{colors.get(level, '#1d2435')};")
        self.setText(text)

