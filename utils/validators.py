from __future__ import annotations

from typing import Iterable


def require_non_empty(value: str, field_name: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field_name} is required.")


def validate_choice(value: str, options: Iterable[str], field_name: str) -> None:
    if value not in options:
        raise ValueError(f"{field_name} must be one of: {', '.join(options)}")

