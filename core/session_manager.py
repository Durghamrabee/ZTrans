from __future__ import annotations

from pathlib import Path

from app.config import AppConfig, ensure_user_data_dirs
from core.models import SessionSnapshot
from utils.file_io import read_json_file, write_json_file


class SessionManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        ensure_user_data_dirs(config)

    def save(self, session: SessionSnapshot, path: Path | None = None) -> Path:
        target = path or self.config.last_session_path
        write_json_file(target, session.to_dict())
        return target

    def load(self, path: Path | None = None) -> SessionSnapshot:
        target = path or self.config.last_session_path
        payload = read_json_file(target, default={})
        if not payload:
            return SessionSnapshot()
        return SessionSnapshot.from_dict(payload)
