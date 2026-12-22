from app.config import AppConfig
from core.transform_pairs_loader import TransformPairsLoader


def test_transform_pairs_loader_reads_library():
    loader = TransformPairsLoader(AppConfig())
    pairs = loader.load()
    assert len(pairs) >= 12
    assert loader.by_id("exp_right") is not None

