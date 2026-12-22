from __future__ import annotations

from typing import Any

from app.config import AppConfig
from utils.file_io import read_json_file


class LocalizationManager:
    def __init__(self, config: AppConfig, language: str = "en") -> None:
        self.config = config
        self.language = language
        self._strings = read_json_file(config.data_dir / "ui_strings.json", default={})

    def set_language(self, language: str) -> None:
        self.language = language

    def get(self, key: str, default: str | None = None, **kwargs: Any) -> str:
        bundle = self._strings.get(self.language, {})
        template = bundle.get(key)
        if template is None:
            template = self._strings.get("en", {}).get(key, default or key)
        return str(template).format(**kwargs)

