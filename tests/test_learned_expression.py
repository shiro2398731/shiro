"""Learned expression tests (2026-12-09)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402
from src.L6_expression.learned import LanguageLearner, tokens  # noqa: E402


def test_no_support_silent():
    c = CognitiveCycle(enable_express=True, seed=7)
    assert "express" not in [str(a) for a in c.available_actions()]
    c._express()
    assert c.last_output is None
    print("       no heard support -> silence")


def test_expression_uses_heard_tokens_only():
    c = CognitiveCycle(enable_express=True, seed=8)
    text = "妈妈抱抱"
    c.observe_text(text)
    c._express()
    assert c.last_output is not None
    assert set(c.last_output) <= set(tokens(text))
    print("       sampled from heard tokens:", c.last_output)


def test_learning_changes_sample_space():
    lm = LanguageLearner()
    lm.hear("甲乙")
    first = set(lm.unigram)
    lm.hear("丙丁")
    assert first < set(lm.unigram)
    print("       learned vocabulary grows:", sorted(lm.unigram))


if __name__ == "__main__":
    test_no_support_silent()
    test_expression_uses_heard_tokens_only()
    test_learning_changes_sample_space()
    print("\n3/3 passed")
