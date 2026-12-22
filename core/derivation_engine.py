from __future__ import annotations

from app.config import AppConfig
from utils.file_io import read_json_file


class DerivationEngine:
    def __init__(self, config: AppConfig) -> None:
        self.templates = read_json_file(config.data_dir / "derivation_templates.json", default={})

    def render(self, template_id: str, style: str, context: dict[str, str] | None = None) -> list[str]:
        context = context or {}
        template = self.templates.get(template_id, {})
        steps = template.get(style, template.get("exam_steps", []))
        rendered = []
        for step in steps:
            try:
                rendered.append(step.format(**context))
            except Exception:
                rendered.append(step)
        return rendered

