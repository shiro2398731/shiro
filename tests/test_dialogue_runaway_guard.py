"""Regression guard for runaway dialogue text (incident 2026-12-20)."""
from __future__ import annotations

import pathlib
import random
import string
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.dialogue import (  # noqa: E402
    DialogueMemory, MAX_GOAL_PHRASE_INPUT_CHARS, MAX_HEARD_TEXT_CHARS,
    MAX_SPOKEN_TEXT_CHARS, MAX_STORED_TURN_TEXT_CHARS, is_repetitive_text,
)


def test_spoke_and_heard_are_bounded():
    dm = DialogueMemory()
    rng = random.Random(1)
    varied = "".join(rng.choice(string.ascii_letters) for _ in range(100000))
    assert is_repetitive_text(varied) is False
    dm.spoke(varied, {"provenance": "reply"})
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


def test_repetitive_output_is_suppressed_but_normal_long_text_is_not():
    phrase = "记住我们的约定 / 开心吗 / 吃了吗 / 点水 / " * 20
    assert is_repetitive_text(phrase) is True
    normal = ("她记得妈妈来喂过她，也记得那次摸头时手心很暖。窗外下雨了，"
              "她把今天看到的几件小事在心里慢慢排好，想等明天再讲给妈妈听。") * 2
    assert len(normal) > 80 and is_repetitive_text(normal) is False
    dm = DialogueMemory()
    dm.spoke("原本的话")
    before = len(dm.turns)
    dm.spoke(phrase)
    assert len(dm.turns) == before and dm.last_output == "原本的话"
    dm.spoke(normal)
    assert len(dm.turns) == before + 1 and dm.last_output == normal[:MAX_SPOKEN_TEXT_CHARS]


if __name__ == "__main__":
    test_spoke_and_heard_are_bounded()
    test_goal_phrase_handles_huge_input_quickly()
    test_append_and_from_dict_cap_legacy_huge_text()
    test_repetitive_output_is_suppressed_but_normal_long_text_is_not()
    print("4/4 passed")
