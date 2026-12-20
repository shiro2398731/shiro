"""Tests for candidate-only memory-goal source policy (not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.goal_source_policy_research import (  # noqa: E402
    goal_source_counts, is_memory_goal_closed_loop, memory_goal_decision,
)


def test_current_memory_only_window_is_closed_loop():
    w = {"input": 0, "concern": 0, "self": 0, "memory": 25, "recall": 7, "unknown": 0}
    assert is_memory_goal_closed_loop(w) is True
    d = memory_goal_decision(w, active_goal_source="memory", active_goal_attempts=2)
    assert d["allow_memory_goal"] is False and d["suggested_action"] == "quiet_or_rest"
    assert goal_source_counts(w)["memory"] == 25 and goal_source_counts(w)["recall"] == 7
    print("closed-loop memory window test passed")


def test_external_or_self_source_opens_goal_selection():
    for k in ("input", "concern", "self"):
        w = {"input": 0, "concern": 0, "self": 0, "memory": 25, "recall": 7, k: 1}
        assert is_memory_goal_closed_loop(w) is False
        d = memory_goal_decision(w)
        assert d["allow_memory_goal"] is True and d["suggested_action"] == "normal_goal_selection"
    # memory goal with attempts below limit still allowed in non-closed windows
    d = memory_goal_decision({"input": 1, "self": 0, "concern": 0, "memory": 2, "recall": 1},
                             active_goal_source="memory", active_goal_attempts=0)
    assert d["allow_memory_goal"] is True
    print("external/self source test passed")


def test_memory_goal_attempt_limit_in_mixed_window():
    w = {"input": 1, "self": 0, "concern": 0, "memory": 25, "recall": 7}
    d = memory_goal_decision(w, active_goal_source="memory", active_goal_attempts=1)
    assert d["allow_memory_goal"] is False and d["closed_loop"] is False
    assert d["reason"] == "memory_goal_attempt_limit_reached"
    print("memory goal attempt limit test passed")


if __name__ == "__main__":
    test_current_memory_only_window_is_closed_loop()
    test_external_or_self_source_opens_goal_selection()
    test_memory_goal_attempt_limit_in_mixed_window()
