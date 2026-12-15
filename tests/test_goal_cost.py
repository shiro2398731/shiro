"""Goal-cost audit tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.goal_cost import summarize  # noqa: E402


def rec(t, d):
    return {"type": t, "data": d}


def test_summarize_goal_rounds():
    rows = [
        rec("turn/start", {"turn": 1}),
        rec("user/message", {"content": [{"type": "text",
                                           "text": "Round: 1/5"}]}),
        rec("assistant/message", {"usage": {
            "totalTokens": 100, "cacheReadTokens": 80}}),
        rec("turn/start", {"turn": 2}),
        rec("assistant/message", {"usage": {
            "totalTokens": 50, "cacheReadTokens": 40}}),
        rec("user/message", {"content": [{"type": "text",
                                           "text": "Round: 2/5"}]}),
        rec("assistant/message", {"usage": {
            "totalTokens": 25, "cacheReadTokens": 20}}),
    ]
    out = summarize(rows, limit=5)
    assert out["goal_rounds"] == 2
    assert out["goal_tokens"] == 175
    assert out["total_tokens"] == 175
    assert out["top_rounds"][0]["round"] == 1
    assert out["top_rounds"][0]["tokens"] == 100
    print("       goal round token summary")


if __name__ == "__main__":
    test_summarize_goal_rounds()
    print("\n1/1 passed")
