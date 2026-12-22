from __future__ import annotations


def friendly_error_message(exc: Exception) -> str:
    return str(exc).strip() or exc.__class__.__name__

