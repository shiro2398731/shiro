"""Tests for fresh 100-seed soft severe danger-boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_soft_danger_validation import run_severe_soft_danger_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_soft_severe_default_premium_below_hard_across_danger():
    sw = run_severe_soft_danger_validation()["danger"]
    for ph in ("0.2", "0.7"):
        dflt = sw[ph]["default"]
        for d in dflt.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, hard, g1, g3 = (dflt[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
        assert abs(g1["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
        assert abs(g1["mean_unmet"] - n["mean_unmet"]) < 0.01
        assert 0.3 < g1["mean_harms"] - n["mean_harms"] < 3.5
        assert g1["mean_novelty"] > n["mean_novelty"] - 0.55
        assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.7
        assert g1["mean_harms"] < hard["mean_harms"] - 0.3
        assert g1["mean_cares"] < hard["mean_cares"] * 0.6
        assert g1["mean_novelty"] > hard["mean_novelty"] - 0.1
        assert g1["mean_safe_probes"] > hard["mean_safe_probes"] + 5
        assert g1["mean_rests"] < hard["mean_rests"]
        assert g3["mean_harms"] > g1["mean_harms"] and g3["mean_cares"] > g1["mean_cares"]
        assert g3["mean_rests"] > g1["mean_rests"]
    print("fresh 100-seed soft severe default-premium danger test passed")


def test_fresh_100_seed_soft_severe_high_distress_levels_across_danger():
    sw = run_severe_soft_danger_validation()["danger"]
    for ph in ("0.2", "0.7"):
        f70 = sw[ph]["initial_fear_070"]
        for d in f70.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, hard, g1, g3 = (f70[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
        assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.5
        assert g1["mean_unmet"] < n["mean_unmet"] * 0.6
        assert g1["mean_harms"] > n["mean_harms"] + 0.3 and g1["mean_harms"] < n["mean_harms"] + 4
        assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.7
        assert g3["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.2
        assert g3["mean_high_fear_steps"] > hard["mean_high_fear_steps"] and g3["mean_high_fear_steps"] < hard["mean_high_fear_steps"] + 1.0
        assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_harms"] > g1["mean_harms"]
        assert g3["mean_safe_probes"] > hard["mean_safe_probes"] + 3
        assert g3["mean_novelty"] > hard["mean_novelty"] - 0.05
        assert g3["mean_cares"] < hard["mean_cares"] * 0.86 and g3["mean_rests"] < hard["mean_rests"]
        assert g1["mean_high_fear_steps"] > g3["mean_high_fear_steps"] and g1["mean_unmet"] > g3["mean_unmet"]
        assert g1["mean_harms"] < g3["mean_harms"] and g1["mean_cares"] < g3["mean_cares"]
        assert g1["mean_safe_probes"] > g3["mean_safe_probes"]
    print("fresh 100-seed soft severe high-distress danger test passed")


def test_soft_danger_validation_reproducible():
    a = simulate_grounded_loop(seed=1003, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    b = simulate_grounded_loop(seed=1003, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    assert a == b
    print("soft severe danger validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_soft_severe_default_premium_below_hard_across_danger()
    test_fresh_100_seed_soft_severe_high_distress_levels_across_danger()
    test_soft_danger_validation_reproducible()
