"""Regression guard for runaway dialogue text (incident 2026-12-20)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import (  # noqa: E402
    DialogueMemory, MAX_GOAL_PHRASE_INPUT_CHARS, MAX_HEARD_TEXT_CHARS,
    MAX_SPOKEN_TEXT_CHARS, MAX_STORED_TURN_TEXT_CHARS,
)


def test_spoke_and_heard_are_bounded():
    dm = DialogueMemory()
    dm.spoke("x" * 100000, {"provenance": "reply"})
    assert len(dm.last_output) == MAX_SPOKEN_TEXT_CHARS
    assert len(dm.turns[-1]["text"]) == MAX_SPOKEN_TEXT_CHARS
    dm.heard("y" * 100000, {"heard": True})
    assert len(dm.last_heard) == MAX_HEARD_TEXT_CHARS
    assert len(dm.turns[-1]["text"]) == MAX_HEARD_TEXT_CHARS


def test_goal_phrase_handles_huge_input_quickly():
    huge = "记住我们的约定 / 开心吗 / 吃了吗 / 点水 / " * 20000
    out = DialogueMemory.goal_phrase(huge)
    assert isinstance(out, str) and len(out) <= 18
    # pathological single huge garbage must not hang/raise
    assert DialogueMemory.goal_phrase("x" * 2000000) == ""


def test_append_and_from_dict_cap_legacy_huge_text():
    dm = DialogueMemory()
    dm._append({"role": "said", "text": "z" * 100000})
    assert len(dm.turns[-1]["text"]) == MAX_STORED_TURN_TEXT_CHARS
    data = dm.to_dict()
    data["turns"] = [{"role": "said", "text": "q" * 5000000}]
    data["last_output"] = "q" * 5000000
    obj = DialogueMemory.from_dict(data)
    assert len(obj.turns) == 1 and len(obj.turns[0]["text"]) == MAX_STORED_TURN_TEXT_CHARS
    assert len(obj.last_output) == MAX_SPOKEN_TEXT_CHARS


if __name__ == "__main__":
    test_spoke_and_heard_are_bounded()
    test_goal_phrase_handles_huge_input_quickly()
    test_append_and_from_dict_cap_legacy_huge_text()
    print("3/3 passed")
