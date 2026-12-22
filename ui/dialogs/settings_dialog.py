from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout


class SettingsDialog(QDialog):
    def __init__(self, settings, themes: list[str], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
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
        form.addRow("Restore last session", self.restore_box)
        form.addRow("Show right panel", self.right_panel_box)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

