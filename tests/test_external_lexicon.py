"""External lexicon adapter tests (pure parsers, no network)."""
from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition import external_lexicon as ext  # noqa: E402


def test_external_related_and_stats():
    stats = ext.stats()
    assert stats["synonym_groups"] >= 1000
    assert stats["antonym_pairs"] >= 500
    assert stats["hypernym_pairs"] >= 1000
    assert ext.related("拾掇房间", "整理屋子") is True
    assert ext.related("修理东西", "整修东西") is True
    assert ext.related("擦一擦窗", "抹窗") is True
    assert ext.related("晚安呀", "妈妈抱抱") is False
    assert ext.related("喜欢猫", "喜欢狗") is False
    print("       external lexicon groups and relations")


if __name__ == "__main__":
    test_external_related_and_stats()
    print("\n1/1 passed")
