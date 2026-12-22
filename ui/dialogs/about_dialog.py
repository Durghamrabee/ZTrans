from __future__ import annotations

from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout

from app.constants import APP_NAME, APP_VERSION


class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About")
        layout = QVBoxLayout(self)
        title = QLabel(f"{APP_NAME}\nVersion {APP_VERSION}")
        title.setObjectName("TitleLabel")
        body = QLabel(
            "A premium-style educational and engineering desktop tool for forward and inverse Z-transform analysis, ROC reasoning, system study, and export workflows."
        )
        body.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(body)

