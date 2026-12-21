"""Tests for candidate-only goal guard (not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.goal_guard_research import (  # noqa: E402
    autonomous_output_allowed, goal_text_reasons, is_degenerate_goal_text,
)


def test_degenerate_goal_texts_caught():
    for t in ("长超长超", "今天 / 今天 / 今天", "妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感", "妈妈妈妈", "好好好好"):
        r = goal_text_reasons(t)
        assert r["degenerate"] is True and r["eligible_as_goal_text"] is False, (t, r)
    print("degenerate goal texts test passed")


def test_coherent_goal_texts_not_degenerate():
    for t in ("记住我们的约定", "妈妈抱抱", "今天学到一个知识点", "看一会书", "喝水"):
        r = goal_text_reasons(t)
        assert r["degenerate"] is False, (t, r)
    assert goal_text_reasons("记住我们的约定")["eligible_as_goal_text"] is True
    # question/meta are ineligible as goals but not "degenerate"
    for t in ("妈妈在吗", "我在把这件事做完"):
        r = goal_text_reasons(t)
        assert r["eligible_as_goal_text"] is False and r["degenerate"] is False, (t, r)
    print("coherent goal texts test passed")


def test_goal_guard_boundary_false_positive_documented():
    # normal emphatic reduplication might be flagged as two_cycle_unit; noted as research tradeoff.
    r = goal_text_reasons("很好很好")
    assert r["degenerate"] is True and "two_cycle_unit" in r["reasons"]
    # laughter interjection/unique1 is handled by unique chars/not two-cycle
    assert goal_text_reasons("哈哈哈哈哈")["degenerate"] is True
    print("goal guard boundary test passed")


def test_autonomous_output_allowed_gate():
    for t in ("你感", "压力2", "长超长超", "长超长聊", "你感妈", "妈妈抱抱"):
        r = autonomous_output_allowed(t)
        assert r["allowed"] is False, (t, r)
    for t in ("今天有点安静", "今天天气好", "我们去散步吧"):
        r = autonomous_output_allowed(t)
        assert r["allowed"] is True, (t, r)
    print("autonomous output gate test passed")


if __name__ == "__main__":
    test_degenerate_goal_texts_caught()
    test_coherent_goal_texts_not_degenerate()
    test_goal_guard_boundary_false_positive_documented()
    test_autonomous_output_allowed_gate()
