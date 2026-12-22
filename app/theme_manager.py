from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.config import AppConfig


class ThemeManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def apply_theme(self, app: QApplication, theme_name: str) -> None:
        theme_path = self.config.style_dir / f"{theme_name}_theme.qss"
        if not theme_path.exists():
            theme_path = self.config.style_dir / "dark_theme.qss"
        app.setStyleSheet(theme_path.read_text(encoding="utf-8"))

    def available_themes(self) -> list[str]:
        return [path.stem.replace("_theme", "") for path in Path(self.config.style_dir).glob("*_theme.qss")]

