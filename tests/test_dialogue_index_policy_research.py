"""Tests for candidate-only throttled DialogueMemory index persistence (not live P2)."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.dialogue_index_policy_research import ThrottledArchiveIndexMemory  # noqa: E402
from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402


def test_throttled_index_writes_less_and_keeps_valid_json():
    tmp = pathlib.Path(tempfile.mkdtemp())
    mem = ThrottledArchiveIndexMemory(capacity=3, archive_path=str(tmp / "archive.jsonl"),
                                      archive_index_path=str(tmp / "index.json"),
                                      flush_every=5, index_text_max_chars=32)
    # append 13 rows -> 10 evictions; every evict appends archive/index in candidate
    for i in range(13):
        mem._append({"role": "said", "text": f"第{i}句普通内容"})
    assert mem.evicted == 10
    # flush every 5 evictions -> exactly 2 writes (and index exists/valid)
    assert mem.index_write_count == 2
    idx = json.loads((tmp / "index.json").read_text(encoding="utf-8"))
    assert isinstance(idx, dict) and len(idx) > 0
    # archive still has all evicted rows (10) with full texts
    lines = (tmp / "archive.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 10
    # explicit flush when dirty writes once; repeated flush no-op
    mem._append({"role": "said", "text": "额外一句普通内容"})  # 11th eviction: dirty, not yet at flush_every
    before = mem.index_write_count
    assert mem.flush_index(force=True) is True
    assert mem.index_write_count == before + 1
    assert mem.flush_index(force=True) is False
    print("throttled index writes test passed")


def test_index_texts_truncated_but_archive_keeps_full_text():
    tmp = pathlib.Path(tempfile.mkdtemp())
    mem = ThrottledArchiveIndexMemory(capacity=2, archive_path=str(tmp / "archive.jsonl"),
                                      archive_index_path=str(tmp / "index.json"),
                                      flush_every=5, index_text_max_chars=16)
    long_text = "很长的旧复读" * 200
    mem._append({"role": "said", "text": "起头一"})
    mem._append({"role": "said", "text": "起头二"})
    mem._append({"role": "said", "text": long_text})  # evicts one old row
    mem._append({"role": "said", "text": "起头三"})
    mem._append({"role": "said", "text": "起头四"})  # triggers 5? with capacity2 evictions after fill
    mem.flush_index(force=True)
    idx = json.loads((tmp / "index.json").read_text(encoding="utf-8"))
    vals = [v for rows in idx.values() for v in rows]
    assert all(len(v) <= 16 for v in vals)
    # archive keeps original evicted row text untruncated (if it was evicted by then)
    arch = (tmp / "archive.jsonl").read_text(encoding="utf-8")
    assert "起头一" in arch
    assert long_text in arch  # archive keeps the full evicted row; only index is truncated
    print("index truncation/archive-preservation test passed")


def test_live_dialogue_class_unchanged_by_research_module():
    # baseline class still accepts repr and is not the subclass
    assert DialogueMemory is not ThrottledArchiveIndexMemory
    assert not issubclass(DialogueMemory, ThrottledArchiveIndexMemory)
    print("live class identity test passed")


if __name__ == "__main__":
    test_throttled_index_writes_less_and_keeps_valid_json()
    test_index_texts_truncated_but_archive_keeps_full_text()
    test_live_dialogue_class_unchanged_by_research_module()
