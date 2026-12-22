from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.models import SessionSnapshot


@dataclass(slots=True)
class AppState:
    session: SessionSnapshot = field(default_factory=SessionSnapshot)
    current_problem_notes: str = ""
    current_result: dict[str, Any] = field(default_factory=dict)

    def set_result(self, payload: dict[str, Any]) -> None:
        self.current_result = payload
        self.session.last_result = payload

