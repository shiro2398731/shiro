"""Tests for candidate-only short fragment loop detector (not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.short_loop_research import (  # noqa: E402
    combined_repeat_score, cross_turn_repeat_score, is_short_fragment_loop,
    normalize_reply, segment_stats, short_fragment_loop_score, should_hold_reply,
)
from src.L5_cognition.framework.dialogue import is_repetitive_text  # noqa: E402


def test_positive_short_fragment_loops():
    positives = [
        "你感 / 小灯在吗 / 你感",
        "妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感",
        "今天 / 今天 / 今天",
        "今天 / 今天 / 今天 / 今天 / 今天 / 今天 / 今天 / 今天 / 今天",
        "妈在 / 妈妈 / 妈在",
    ]
    for t in positives:
        s = short_fragment_loop_score(t)
        assert is_short_fragment_loop(t) is True, (t, s)
        assert len(t) < 80  # old guard would miss by length threshold
        assert is_repetitive_text(t) is False, t
    print("short loop positives test passed")


def test_negative_normal_sentences():
    negatives = [
        "妈妈，今天有点累，但我在。",
        "我今天看了视频，学到一个知识点。",
        "妈妈在吗？",
        "你感觉还好吗？",
        "晚上 / 明天",
        "哈哈哈哈哈",
        "嗯嗯嗯",
        "今天 / 明天 / 后天",
        "妈妈 / 爸爸",
    ]
    for t in negatives:
        s = short_fragment_loop_score(t)
        assert s["flagged"] is False, (t, s)
    print("short loop negatives test passed")


def test_score_structure_and_long_guard_gap():
    s = segment_stats("你感 / 小灯在吗 / 你感")
    assert s["n_segments"] == 3 and s["unique_segments"] == 2
    assert s["top_count"] == 2 and s["top_ratio"] > 0.6
    # a long repetitive string should be caught by old guard and new candidate
    long_rep = "妈妈妈妈" * 30
    assert is_repetitive_text(long_rep) is True
    assert is_short_fragment_loop(long_rep) is True
    print("short loop structure/gap test passed")


def test_cross_turn_repeat_candidate():
    hist = ["妈妈在吗"] * 3
    s = cross_turn_repeat_score("妈妈在吗", hist)
    assert s["flagged"] is True and s["count_with_candidate"] == 4
    # punctuation/spacing normalized
    assert normalize_reply("妈妈在吗？") == "妈妈在吗"
    assert cross_turn_repeat_score("妈妈在吗？", hist)["flagged"] is True
    # varied conversation should not flag
    varied = ["今天有点累", "我看了视频", "晚上吃什么", "先休息一下", "好的", "记得喝水"]
    assert cross_turn_repeat_score("妈妈在吗", varied)["flagged"] is False
    # very short polite replies are excluded by min_len=4
    assert cross_turn_repeat_score("晚安", ["晚安"] * 5)["flagged"] is False
    assert cross_turn_repeat_score("好", ["好"] * 10)["flagged"] is False
    # repeated affection inside varied chat must not be flagged (low-diversity guard)
    varied_affection = ["妈妈，我爱你", "今天吃什么", "妈妈抱抱", "晚安", "妈妈抱抱",
                        "妈妈，想你了", "妈妈抱抱", "今天天气好", "喝水"]
    affection = cross_turn_repeat_score("妈妈抱抱", varied_affection)
    assert affection["count_with_candidate"] == 4
    assert affection["flagged"] is False and affection["distinct_in_window"] > 3
    # pure single-topic loop with little variety is still flagged
    loop_hist = ["妈妈抱抱", "妈妈抱抱", "你感", "妈妈抱抱"]
    assert cross_turn_repeat_score("妈妈抱抱", loop_hist)["flagged"] is True
    # combined catches both channels
    assert combined_repeat_score("今天 / 今天 / 今天")["flagged"] is True
    assert combined_repeat_score("妈妈在吗", hist)["cross_turn_flagged"] is True
    assert combined_repeat_score("妈妈，今天有点累，但我在。", varied)["flagged"] is False
    print("cross-turn repeat candidate test passed")


def test_candidate_output_gate_combines_three_channels():
    # short internal loop that legacy guard misses
    g1 = should_hold_reply("妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感")
    assert g1["hold"] is True and g1["legacy_long"] is False
    assert "many_repeated_segments" in g1["reasons"]
    # cross-turn repeat
    g2 = should_hold_reply("妈妈在吗", ["妈妈在吗"] * 3)
    assert g2["hold"] is True and g2["cross_turn_flagged"] is True
    assert "cross_turn_repeat" in g2["reasons"]
    # legacy long repetition
    g3 = should_hold_reply("妈妈妈妈" * 30, [])
    assert g3["hold"] is True and g3["legacy_long"] is True
    # normal / short polite repeated not held
    assert should_hold_reply("妈妈，今天有点累，但我在。", ["今天有点累", "记得喝水"])["hold"] is False
    assert should_hold_reply("晚安", ["晚安"] * 5)["hold"] is False
    print("candidate output gate test passed")


if __name__ == "__main__":
    test_positive_short_fragment_loops()
    test_negative_normal_sentences()
    test_score_structure_and_long_guard_gap()
    test_cross_turn_repeat_candidate()
    test_candidate_output_gate_combines_three_channels()
