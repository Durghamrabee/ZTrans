from __future__ import annotations

from app.config import AppConfig
from core.models import ExampleRecord, PracticeQuestion
from utils.file_io import read_json_file


class ExamplesManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def load_examples(self) -> list[ExampleRecord]:
        payload = read_json_file(self.config.data_dir / "examples.json", default=[])
        return [ExampleRecord(**item) for item in payload]

    def load_practice_questions(self) -> list[PracticeQuestion]:
        payload = read_json_file(self.config.data_dir / "practice_sets.json", default={"sets": []})
        questions: list[PracticeQuestion] = []
        for section in payload.get("sets", []):
            for item in section.get("questions", []):
                questions.append(PracticeQuestion(**item))
        return questions

