"""Regression tests for 2026-12-21 live P2 maintenance guards (temporary dirs only)."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import atexit
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402


_TEMP_DIRS = []


def _mkdtemp() -> pathlib.Path:
    p = pathlib.Path(tempfile.mkdtemp(prefix="dsh_p2_guard_"))
    _TEMP_DIRS.append(p)
    return p


@atexit.register
def _cleanup_temp_dirs():
    for p in _TEMP_DIRS:
        shutil.rmtree(p, ignore_errors=True)


def test_live_index_caps_rows_and_batches_writes():
    tmp = _mkdtemp()
    mem = DialogueMemory(capacity=3, archive_path=str(tmp / "a.jsonl"),
                         archive_index_path=str(tmp / "i.json"))
    long_text = "长旧复读文本" * 200
    # trigger evictions through live _append path; 13 rows/cap3 -> 10 evicted (flush point)
    for i in range(13):
        mem._append({"role": "said", "text": long_text + str(i)})
    assert mem.evicted == 10
    idx_path = tmp / "i.json"
    assert idx_path.exists()
    first = idx_path.read_bytes()
    idx = json.loads(first.decode("utf-8"))
    vals = [v for rows in idx.values() for v in rows]
    assert vals and all(len(v) <= 512 for v in vals)
    # 11th eviction: should not rewrite the index file every eviction
    mem._append({"role": "said", "text": "新句子独特令牌甲乙丙丁"})
    assert mem.evicted == 11 and idx_path.read_bytes() == first
    # fill to 20th eviction: flush happens again and includes later rows
    for i in range(9):
        mem._append({"role": "said", "text": "后续正常句子" + str(i)})
    assert mem.evicted == 20 and idx_path.read_bytes() != first
    print("live index cap/batch test passed")


def test_live_recall_does_not_fall_back_to_archive_tail():
    tmp = _mkdtemp()
    archive = tmp / "a.jsonl"
    archive.write_text('{"role":"said","text":"你感 / 小灯在吗 / 你感"}\n', encoding="utf-8")
    index = tmp / "i.json"
    index.write_text('{"__archive_index_cleared_20261221__": []}', encoding="utf-8")
    mem = DialogueMemory.load(str(tmp / "mem.json"), archive_path=str(archive), archive_index_path=str(index))
    assert mem.recall_archived("你感") == ""
    assert mem.recall_archived("小灯") == ""
    print("live recall no tail fallback test passed")


def test_live_spoke_blocks_short_fragment_and_accepts_normal():
    mem = DialogueMemory()
    mem.spoke("你感 / 小灯在吗 / 你感")
    assert mem.last_output == "" and len(mem.turns) == 0
    mem.spoke("妈妈，今天有点累，但我在。")
    assert mem.last_output.startswith("妈妈，今天") and len(mem.turns) == 1
    print("live spoke short-loop gate test passed")


def test_live_no_archive_full_read_association_or_empty_index_fallback():
    tmp = _mkdtemp()
    archive = tmp / "a.jsonl"
    archive.write_text(
        '{"role":"heard","text":"喝水"}\n{"role":"said","text":"好的"}\n',
        encoding="utf-8")
    mem = DialogueMemory(archive_path=str(archive))
    # maintenance: bounded tail read still allows clean small-archive pairs
    assert mem.associate_archived("喝水呀") == "好的"
    # degenerate fragment pairs are filtered out
    bad = tmp / "bad.jsonl"
    bad.write_text('{"role":"heard","text":"你感 / 小灯在吗 / 你感"}\n{"role":"said","text":"长超长超"}\n', encoding="utf-8")
    mem_bad = DialogueMemory(archive_path=str(bad))
    assert mem_bad.associate_archived("你感") == ""
    # empty index must not trigger a tail scan/read of archive
    assert mem.recall_archived("妈妈在吗") == ""
    # large archive must not be fully read/rebuilt; marker written instead
    big = tmp / "big.jsonl"
    with big.open("wb") as f:
        f.truncate(64 * 1024 * 1024 + 1)
    idx = tmp / "big_index.json"
    mem2 = DialogueMemory(archive_path=str(big), archive_index_path=str(idx))
    mem2.rebuild_archive_index()
    data = json.loads(idx.read_text(encoding="utf-8"))
    assert list(data.keys()) == ["__archive_index_too_large_rebuild_skipped__"]
    print("live no-archive-full-read test passed")


if __name__ == "__main__":
    test_live_index_caps_rows_and_batches_writes()
    test_live_recall_does_not_fall_back_to_archive_tail()
    test_live_spoke_blocks_short_fragment_and_accepts_normal()
    test_live_no_archive_full_read_association_or_empty_index_fallback()
