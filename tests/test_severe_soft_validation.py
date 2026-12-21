"""Tests for fresh 100-seed soft severe care validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_soft_validation import run_severe_soft_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_soft_severe_default_premium_and_gain_ordering():
    c = run_severe_soft_validation()["configs"]
    for row in c.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    d = c["default"]
    n, hard = d["nocare"], d["hard_severe_08"]
    g1, g2, g3 = d["soft_gain1"], d["soft_gain2"], d["soft_gain3"]
    for x in (g1, g2, g3):
        assert abs(x["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
        assert abs(x["mean_unmet"] - n["mean_unmet"]) < 0.005
    assert 1.3 < g1["mean_harms"] - n["mean_harms"] < 2.2
    assert g1["mean_harms"] < hard["mean_harms"] - 1
    assert g1["mean_novelty"] > n["mean_novelty"] - 0.3 and g1["mean_novelty"] > hard["mean_novelty"] + 0.15
    assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.8 and g1["mean_safe_probes"] > hard["mean_safe_probes"] + 10
    assert g1["mean_cares"] < hard["mean_cares"] * 0.6 and g1["mean_rests"] < hard["mean_rests"] - 15
    for key in ("mean_harms", "mean_cares", "mean_rests"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] < vals[1] < vals[2], (key, vals)
    for key in ("mean_novelty", "mean_safe_probes"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] > vals[1] > vals[2], (key, vals)
    print("fresh 100-seed soft severe default/gain ordering test passed")


def test_fresh_100_seed_soft_severe_spans_relief_levels_at_high_fear():
    c = run_severe_soft_validation()["configs"]
    for label, limit_n in (("initial_fear_070", 0.55), ("initial_fear_090", 0.3)):
        n, hard = c[label]["nocare"], c[label]["hard_severe_08"]
        g1, g2, g3 = (c[label][k] for k in ("soft_gain1", "soft_gain2", "soft_gain3"))
        # gain1: large/low-cost relief
        assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * (0.5 if label.endswith("070") else 0.45)
        assert g1["mean_unmet"] < n["mean_unmet"] * limit_n
        assert g1["mean_harms"] < n["mean_harms"] + 2.5 and g1["mean_harms"] < hard["mean_harms"] - 1.5
        assert g1["mean_safe_probes"] > 60
        # gain ordering: more relief, more cost
        for key in ("mean_high_fear_steps", "mean_unmet"):
            vals = [g1[key], g2[key], g3[key]]
            assert vals[0] > vals[1] > vals[2], (label, key, vals)
        for key in ("mean_harms", "mean_cares"):
            vals = [g1[key], g2[key], g3[key]]
            assert vals[0] < vals[1] < vals[2], (label, key, vals)
        for key in ("mean_safe_probes", "mean_novelty"):
            vals = [g1[key], g2[key], g3[key]]
            assert vals[0] > vals[1] > vals[2], (label, key, vals)
        # gain3 nears hard severe relief with lower cost
        assert g3["mean_high_fear_steps"] < hard["mean_high_fear_steps"] * 2.0
        assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
        assert g3["mean_novelty"] > hard["mean_novelty"] and g3["mean_cares"] < hard["mean_cares"]
    print("fresh 100-seed soft severe relief-levels test passed")


def test_severe_soft_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, initial_care_available=0.80,
                               care_mode="severe_graded_soft", severe_soft_gain=2.0)
    b = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, initial_care_available=0.80,
                               care_mode="severe_graded_soft", severe_soft_gain=2.0)
    assert a == b
    print("severe soft validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_soft_severe_default_premium_and_gain_ordering()
    test_fresh_100_seed_soft_severe_spans_relief_levels_at_high_fear()
    test_severe_soft_validation_reproducible()
