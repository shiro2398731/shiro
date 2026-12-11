"""Volition policy tests (optional autonomy, not service KPIs)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.framework.volition import Volition  # noqa: E402


def test_non_question_can_be_withheld():
    v = Volition()
    assert not v.should_reply(v.urgency("今天天气"))
    print("       non-question withheld:", v.urgency("今天天气"))


def test_question_passes_threshold():
    v = Volition()
    assert v.should_reply(v.urgency("你在吗？"))
    print("       question passes:", v.urgency("你在吗？"))


def test_high_tension_raises_urgency():
    v = Volition()
    low = v.urgency("今天天气", tension=0.0)
    high = v.urgency("今天天气", tension=0.9)
    assert high > low
    print("       tension raises urgency:", low, "->", high)


if __name__ == "__main__":
    test_non_question_can_be_withheld()
    test_question_passes_threshold()
    test_high_tension_raises_urgency()
    print("\n3/3 passed")
