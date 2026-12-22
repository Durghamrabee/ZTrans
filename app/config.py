from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import os

from app.constants import APP_NAME, DEFAULT_DERIVATION_STYLE, DEFAULT_LANGUAGE, DEFAULT_THEME


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
UI_DIR = PROJECT_ROOT / "ui"
STYLE_DIR = UI_DIR / "styles"
ASSETS_DIR = PROJECT_ROOT / "assets"

_appdata = os.environ.get("APPDATA")
USER_DATA_DIR = Path(_appdata) / APP_NAME if _appdata else Path.home() / f".{APP_NAME.lower().replace(' ', '_')}"
SETTINGS_PATH = USER_DATA_DIR / "settings.json"
LAST_SESSION_PATH = USER_DATA_DIR / "last_session.json"
LOG_PATH = USER_DATA_DIR / "app.log"


@dataclass(slots=True)
class AppConfig:
    project_root: Path = PROJECT_ROOT
    data_dir: Path = DATA_DIR
    style_dir: Path = STYLE_DIR
    assets_dir: Path = ASSETS_DIR
    user_data_dir: Path = USER_DATA_DIR
    settings_path: Path = SETTINGS_PATH
    last_session_path: Path = LAST_SESSION_PATH
    log_path: Path = LOG_PATH
    default_theme: str = DEFAULT_THEME
    default_language: str = DEFAULT_LANGUAGE
    default_derivation_style: str = DEFAULT_DERIVATION_STYLE
    supported_languages: list[str] = field(default_factory=lambda: ["en", "ar"])


def ensure_user_data_dirs(config: AppConfig) -> None:
    config.user_data_dir.mkdir(parents=True, exist_ok=True)

