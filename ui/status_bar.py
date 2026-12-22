from __future__ import annotations

from PySide6.QtWidgets import QLabel, QProgressBar, QStatusBar


class AppStatusBar(QStatusBar):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.message_label = QLabel("Ready")
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        self.progress.setVisible(False)
        self.progress.setRange(0, 0)
        self.addWidget(self.message_label, 1)
        self.addPermanentWidget(self.progress)

    def show_message_text(self, text: str) -> None:
        self.message_label.setText(text)

    def set_busy(self, busy: bool) -> None:
        self.progress.setVisible(busy)

