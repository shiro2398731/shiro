"""Tests for fresh 100-seed protection-window tail-risk validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_protection_tail_validation import run_protection_tail_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_protection_tail_means_and_ordering():
    t = run_protection_tail_validation()["tail"]
    for row in t.values():
        for d in row.values():
            assert d["min"] <= d["median"] <= d["p90"] <= d["max"]
    assert abs(t["nocare"]["harms"]["mean"] - 13.87) < 0.05
    assert abs(t["hard_k30"]["harms"]["mean"] - 11.06) < 0.05
    assert abs(t["soft_g3_k30"]["harms"]["mean"] - 11.24) < 0.05
    assert abs(t["soft_g1_k30"]["harms"]["mean"] - 11.45) < 0.05
    print("fresh 100-seed protection tail means/structure test passed")


def test_fresh_100_seed_protection_k30_cuts_harms_and_high_fear_tails():
    t = run_protection_tail_validation()["tail"]
    n, h0, h30, g30, g1 = (t[k] for k in ("nocare", "hard_k0", "hard_k30", "soft_g3_k30", "soft_g1_k30"))
    g0 = t["soft_g3_k0"]
    # k30 harms tails below no-care and below k0
    assert h30["harms"]["max"] < n["harms"]["max"] - 2 and h30["harms"]["max"] < h0["harms"]["max"] - 5
    assert h30["harms"]["p90"] < n["harms"]["p90"] - 2 and h30["harms"]["median"] < n["harms"]["median"] - 2
    assert g30["harms"]["max"] < n["harms"]["max"] - 2 and g30["harms"]["max"] < g0["harms"]["max"] - 5
    assert g1["harms"]["max"] < n["harms"]["max"] - 2
    # high-fear tails: hard k30 max2 (vs no-care16/k0 6); g3 k30 p90 down but max9 residual > hard2; g1 max10
    assert h30["high_fear_steps"]["max"] < h0["high_fear_steps"]["max"] - 2
    assert h30["high_fear_steps"]["p90"] < n["high_fear_steps"]["p90"] - 10
    assert g30["high_fear_steps"]["median"] < g0["high_fear_steps"]["median"]
    assert g30["high_fear_steps"]["p90"] < g0["high_fear_steps"]["p90"] - 0.5
    assert g30["high_fear_steps"]["max"] > h30["high_fear_steps"]["max"] + 4
    assert g30["high_fear_steps"]["max"] >= 7
    assert g1["high_fear_steps"]["p90"] < n["high_fear_steps"]["p90"] - 5
    assert g1["high_fear_steps"]["max"] < n["high_fear_steps"]["max"] - 4
    assert g1["high_fear_steps"]["max"] > h30["high_fear_steps"]["max"] + 4
    # unmet tail and cares tail lower than k0; safe probes worst-case above no-care
    assert h30["unmet_integral"]["max"] < n["unmet_integral"]["max"] - 0.5
    assert h30["cares"]["max"] < h0["cares"]["max"] - 15 and g30["cares"]["max"] < g0["cares"]["max"] - 10
    for x in (h30, g30, g1):
        assert x["safe_probes"]["min"] > n["safe_probes"]["min"]
    assert h30["safe_probes"]["min"] > h0["safe_probes"]["min"] + 20
    # novelty: near no-care; hard k30 median/p90 slightly lower (~.1) but worst-case min higher
    assert h30["novelty"]["median"] > n["novelty"]["median"] - 0.2
    assert h30["novelty"]["p90"] > n["novelty"]["p90"] - 0.2
    assert h30["novelty"]["min"] > n["novelty"]["min"]
    assert g30["novelty"]["median"] > n["novelty"]["median"] - 0.1
    assert g30["novelty"]["min"] > n["novelty"]["min"]
    print("fresh 100-seed protection k30 tail trade-off test passed")


def test_protection_tail_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded", post_care_protect_steps=30)
    b = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded", post_care_protect_steps=30)
    assert a == b
    print("protection tail validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_protection_tail_means_and_ordering()
    test_fresh_100_seed_protection_k30_cuts_harms_and_high_fear_tails()
    test_protection_tail_validation_reproducible()
