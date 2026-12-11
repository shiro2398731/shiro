"""Learned expression tests (2026-12-09)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle, MentalAction  # noqa: E402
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


def test_step_preserves_learned_output():
    c = CognitiveCycle(enable_express=True, seed=9,
                       express_requires_concern=False)
    c.observe_text("妈妈抱抱")
    for _ in range(30):
        r = c.step()
        if r["action"] == "express":
            assert c.last_output is not None
            print("       step preserves output:", c.last_output)
            return
    raise AssertionError("EXPRESS was not selected")


def test_expression_requires_concern():
    c = CognitiveCycle(enable_express=True, seed=10)
    c.language.hear("妈妈抱抱")
    assert MentalAction.EXPRESS not in c.available_actions()
    c.observe_prediction("region", 1, 2)
    assert MentalAction.EXPRESS in c.available_actions()
    c.observe_prediction("region", 2, 2)
    assert MentalAction.EXPRESS not in c.available_actions()
    print("       expression is closed again when the concern resolves")


def test_unseen_tokens_create_language_concern():
    c = CognitiveCycle(enable_express=True, seed=11)
    c.observe_text("你好？")
    rows = c.unresolved_concerns()
    assert any(r["key"].startswith("language:") for r in rows)
    print("       unseen tokens created language concern")


def test_expression_uses_concern_tokens():
    c = CognitiveCycle(enable_express=True, seed=12)
    c.observe_text("你好？")
    c._express()
    assert c.last_output is not None
    assert set(c.last_output) <= set("你好")
    print("       expression sampled from concern tokens:", c.last_output)


if __name__ == "__main__":
    test_no_support_silent()
    test_expression_uses_heard_tokens_only()
    test_learning_changes_sample_space()
    test_step_preserves_learned_output()
    test_expression_requires_concern()
    test_unseen_tokens_create_language_concern()
    test_expression_uses_concern_tokens()
    print("\n7/7 passed")
