"""Tests for fresh 100-seed severe/soft care tail-risk validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_soft_tail_validation import run_severe_soft_tail_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_tail_means_and_structure():
    t = run_severe_soft_tail_validation()["tail"]
    n, hard, g1, g3 = (t[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    assert abs(n["high_fear_steps"]["mean"] - 11.05) < 0.05
    assert abs(g1["high_fear_steps"]["mean"] - 5.0) < 0.05
    assert abs(g3["high_fear_steps"]["mean"] - 1.86) < 0.05
    assert abs(hard["high_fear_steps"]["mean"] - 1.28) < 0.05
    for row in t.values():
        for d in row.values():
            assert d["min"] <= d["median"] <= d["p90"] <= d["max"]
    print("fresh 100-seed tail means/structure test passed")


def test_fresh_100_seed_tail_tradeoffs_replicate():
    t = run_severe_soft_tail_validation()["tail"]
    n, hard, g1, g3 = (t[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    # gain1 cuts high-fear median/p90/max vs no-care, but raises harms tail ~+3
    assert g1["high_fear_steps"]["median"] <= n["high_fear_steps"]["median"] - 5
    assert g1["high_fear_steps"]["p90"] <= n["high_fear_steps"]["p90"] - 4
    assert g1["high_fear_steps"]["max"] <= n["high_fear_steps"]["max"] - 4
    assert 1 < g1["harms"]["p90"] - n["harms"]["p90"] < 3
    assert g1["harms"]["max"] == n["harms"]["max"] + 3
    assert g1["harms"]["max"] < hard["harms"]["max"]
    # hard has cleanest high-fear tail but heaviest harms/cares tail
    assert hard["high_fear_steps"]["p90"] < g1["high_fear_steps"]["p90"]
    assert hard["high_fear_steps"]["max"] < g1["high_fear_steps"]["max"]
    assert hard["harms"]["p90"] > g1["harms"]["p90"] + 1
    assert hard["harms"]["max"] > g1["harms"]["max"]
    assert hard["cares"]["max"] > g1["cares"]["max"] + 10
    # gain3 median like hard, but its high-fear tail is heavier than hard; harm/care tails lighter than hard
    assert abs(g3["high_fear_steps"]["median"] - hard["high_fear_steps"]["median"]) < 0.1
    assert g3["high_fear_steps"]["p90"] > hard["high_fear_steps"]["p90"] + 0.5
    assert g3["high_fear_steps"]["max"] > hard["high_fear_steps"]["max"] + 2
    assert g3["harms"]["p90"] < hard["harms"]["p90"] - 0.5
    assert g3["cares"]["max"] < hard["cares"]["max"] - 3
    # every care mode lowers worst-case and median safe probes vs no-care
    for x in (hard, g1, g3):
        assert x["safe_probes"]["min"] < n["safe_probes"]["min"] - 5
        assert x["safe_probes"]["median"] < n["safe_probes"]["median"]
    # unmet tail: gain1 below no-care but above hard at p90
    assert g1["unmet_integral"]["p90"] < n["unmet_integral"]["p90"] - 0.2
    assert g1["unmet_integral"]["p90"] > hard["unmet_integral"]["p90"] + 0.2
    assert g1["unmet_integral"]["max"] < n["unmet_integral"]["max"] - 0.1
    print("fresh 100-seed tail trade-off test passed")


def test_severe_soft_tail_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    b = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    assert a == b
    print("severe soft tail validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_tail_means_and_structure()
    test_fresh_100_seed_tail_tradeoffs_replicate()
    test_severe_soft_tail_validation_reproducible()
