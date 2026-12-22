from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.config import AppConfig, ensure_user_data_dirs
from app.constants import DEFAULT_DERIVATION_STYLE, DEFAULT_LANGUAGE, DEFAULT_THEME
from utils.file_io import read_json_file, write_json_file


@dataclass(slots=True)
class UserSettings:
    theme: str = DEFAULT_THEME
    language: str = DEFAULT_LANGUAGE
    derivation_style: str = DEFAULT_DERIVATION_STYLE
    recent_files: list[str] = field(default_factory=list)
    restore_last_session: bool = True
    show_right_panel: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "theme": self.theme,
            "language": self.language,
            "derivation_style": self.derivation_style,
            "recent_files": list(self.recent_files),
            "restore_last_session": self.restore_last_session,
            "show_right_panel": self.show_right_panel,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "UserSettings":
        return cls(
            theme=payload.get("theme", DEFAULT_THEME),
            language=payload.get("language", DEFAULT_LANGUAGE),
            derivation_style=payload.get("derivation_style", DEFAULT_DERIVATION_STYLE),
            recent_files=payload.get("recent_files", []),
            restore_last_session=payload.get("restore_last_session", True),
            show_right_panel=payload.get("show_right_panel", True),
        )


class SettingsManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        ensure_user_data_dirs(config)

    def load(self) -> UserSettings:
        payload = read_json_file(self.config.settings_path, default={})
        return UserSettings.from_dict(payload)

    def save(self, settings: UserSettings) -> None:
        ensure_user_data_dirs(self.config)
        write_json_file(self.config.settings_path, settings.to_dict())

