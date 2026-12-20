"""Tests for candidate-only composed safe DialogueMemory (temporary dirs; NOT live P2)."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.candidate_safe_memory import CandidateSafeDialogueMemory  # noqa: E402
from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402


def test_candidate_safe_memory_blocks_short_loops_and_throttles_index():
    tmp = pathlib.Path(tempfile.mkdtemp())
    mem = CandidateSafeDialogueMemory(capacity=3, archive_path=str(tmp / "archive.jsonl"),
                                      archive_index_path=str(tmp / "index.json"),
                                      flush_every=5, index_text_max_chars=32)
    # short internal loops held: no last_output / no turn added
    mem.spoke("你感 / 小灯在吗 / 你感")
    mem.spoke("妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感")
    assert mem.held_replies == 2 and mem.last_output == ""
    assert len(mem.turns) == 0
    # normal sentence accepted
    mem.spoke("妈妈，今天有点累，但我在。")
    assert mem.last_output.startswith("妈妈，今天") and len(mem.turns) == 1
    # fill capacity and force evictions; index writes batched every 5 evictions
    for i in range(12):
        mem.spoke(f"这是一段正常的话第{i}句。")
    assert mem.evicted >= 10
    assert mem.index_write_count == mem.evicted // 5
    idx = json.loads((tmp / "index.json").read_text(encoding="utf-8"))
    assert isinstance(idx, dict) and len(idx) > 0
    lines = (tmp / "archive.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == mem.evicted
    # live class is separate / unchanged identity
    assert not issubclass(DialogueMemory, CandidateSafeDialogueMemory)
    print("candidate safe memory composition test passed")


def test_candidate_safe_memory_cross_turn_gate_uses_turns_context():
    tmp = pathlib.Path(tempfile.mkdtemp())
    mem = CandidateSafeDialogueMemory(capacity=5, archive_path=str(tmp / "archive.jsonl"),
                                      archive_index_path=str(tmp / "index.json"), flush_every=5)
    for _ in range(3):
        mem.spoke("妈妈在吗")
    before = mem.held_replies
    mem.spoke("妈妈在吗")  # 4th in last 10 low-diversity context -> held
    assert mem.held_replies == before + 1
    assert "cross_turn_repeat" in mem.last_hold_reasons
    # varied affection inside varied chat should not be held
    mem2 = CandidateSafeDialogueMemory(capacity=20, archive_path=str(tmp / "a2.jsonl"),
                                       archive_index_path=str(tmp / "i2.jsonl"), flush_every=5)
    for t in ["妈妈，我爱你", "今天吃什么", "妈妈抱抱", "晚安", "妈妈抱抱", "妈妈，想你了",
              "妈妈抱抱", "今天天气好", "喝水"]:
        mem2.spoke(t)
    mem2.spoke("妈妈抱抱")
    assert mem2.held_replies == 0
    print("candidate safe memory cross-turn test passed")


if __name__ == "__main__":
    test_candidate_safe_memory_blocks_short_loops_and_throttles_index()
    test_candidate_safe_memory_cross_turn_gate_uses_turns_context()
