from __future__ import annotations

from pathlib import Path

from app.config import AppConfig
from core.models import TransformPair
from utils.file_io import read_json_file


class TransformPairsLoader:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._pairs: list[TransformPair] | None = None

    def load(self) -> list[TransformPair]:
        if self._pairs is None:
            payload = read_json_file(self.config.data_dir / "transform_pairs.json", default=[])
            self._pairs = [TransformPair(**item) for item in payload]
        return list(self._pairs)

    def by_id(self, pair_id: str) -> TransformPair | None:
        return next((pair for pair in self.load() if pair.id == pair_id), None)

    def search(self, query: str) -> list[TransformPair]:
        query = query.strip().lower()
        if not query:
            return self.load()
        results: list[TransformPair] = []
        for pair in self.load():
            haystacks = [pair.id, pair.name, pair.title, pair.time_expression, pair.z_expression, pair.notes]
            haystacks.extend(pair.aliases)
            haystacks.extend(pair.tags)
            if any(query in str(item).lower() for item in haystacks):
                results.append(pair)
        return results

