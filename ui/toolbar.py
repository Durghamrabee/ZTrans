from __future__ import annotations

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QToolBar


class AppToolBar(QToolBar):
    def __init__(self, localization, parent=None) -> None:
        super().__init__(parent)
        self.setMovable(False)
        self.actions_map: dict[str, QAction] = {}
        self._build_actions(localization)

    def _build_actions(self, localization) -> None:
        action_specs = [
            ("new_problem", localization.get("toolbar.new_problem"), "Ctrl+N"),
            ("open_example", localization.get("toolbar.open_example"), "Ctrl+E"),
            ("save_session", localization.get("toolbar.save_session"), "Ctrl+S"),
            ("load_session", localization.get("toolbar.load_session"), "Ctrl+O"),
            ("export_pdf", localization.get("toolbar.export_pdf"), "Ctrl+P"),
            ("export_markdown", localization.get("toolbar.export_markdown"), "Ctrl+M"),
            ("copy_result", localization.get("toolbar.copy_result"), "Ctrl+Shift+C"),
            ("copy_latex", localization.get("toolbar.copy_latex"), "Ctrl+L"),
            ("settings", localization.get("toolbar.settings"), None),
            ("about", localization.get("toolbar.about"), None),
        ]
        for key, label, shortcut in action_specs:
            action = QAction(label, self)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            self.addAction(action)
            self.actions_map[key] = action

