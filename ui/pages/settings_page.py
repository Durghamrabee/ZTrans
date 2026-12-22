from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QPushButton, QVBoxLayout, QWidget


class SettingsPage(QWidget):
    save_requested = Signal(dict)

    def __init__(self, settings, themes: list[str], parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(themes)
        self.theme_combo.setCurrentText(settings.theme)
        self.language_combo = QComboBox()
        self.language_combo.addItems(["en", "ar"])
        self.language_combo.setCurrentText(settings.language)
        self.restore_box = QCheckBox()
        self.restore_box.setChecked(settings.restore_last_session)
        self.right_panel_box = QCheckBox()
        self.right_panel_box.setChecked(settings.show_right_panel)
        form.addRow("Theme", self.theme_combo)
        form.addRow("Language", self.language_combo)
        form.addRow("Restore Last Session", self.restore_box)
        form.addRow("Show Right Panel", self.right_panel_box)
        save_button = QPushButton("Save Settings")
        save_button.clicked.connect(self._emit_save)
        layout.addLayout(form)
        layout.addWidget(save_button)
        layout.addStretch(1)

    def _emit_save(self) -> None:
        self.save_requested.emit(
            {
                "theme": self.theme_combo.currentText(),
                "language": self.language_combo.currentText(),
                "restore_last_session": self.restore_box.isChecked(),
                "show_right_panel": self.right_panel_box.isChecked(),
            }
        )
