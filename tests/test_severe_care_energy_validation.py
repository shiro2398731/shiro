"""Tests for fresh 100-seed severe/soft care fatigue validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_care_energy_validation import run_severe_care_energy_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_severe_soft_fatigue_safety_and_cost_ordering():
    sw = run_severe_care_energy_validation()["energy"]
    for e in ("0.15", "0.3", "0.5", "0.8"):
        group = sw[e]
        for d in group.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, hard, g1, g3 = (group[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
        # all care variants relieve high-fear even at low initial energy
        assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        assert g3["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        assert hard["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        # soft gain1 cheaper than hard; gain3 costs between them and reduces more fear than gain1
        assert g1["mean_harms"] < hard["mean_harms"] and g1["mean_cares"] < hard["mean_cares"]
        assert g1["mean_safe_probes"] > hard["mean_safe_probes"]
        assert g3["mean_harms"] > g1["mean_harms"] and g3["mean_harms"] < hard["mean_harms"]
        assert g3["mean_high_fear_steps"] < g1["mean_high_fear_steps"]
        assert hard["mean_high_fear_steps"] < g3["mean_high_fear_steps"]
        assert g3["mean_novelty"] > hard["mean_novelty"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
        assert g3["mean_cares"] < hard["mean_cares"] and g3["mean_rests"] < hard["mean_rests"]
    print("fresh 100-seed severe soft fatigue safety/cost ordering test passed")


def test_fresh_100_seed_fatigue_shrinks_relief_space_gain1_low_cost_partial():
    sw = run_severe_care_energy_validation()["energy"]
    # deep fatigue E=.15: baseline high-fear is lower than E=.80; gain1 partial relief with small cost
    d = sw["0.15"]
    n, hard, g1, g3 = (d[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    assert n["mean_high_fear_steps"] < 8 and n["mean_high_fear_steps"] < sw["0.8"]["nocare"]["mean_high_fear_steps"]
    assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.75
    assert g1["mean_unmet"] < n["mean_unmet"] * 0.7
    assert g1["mean_harms"] < n["mean_harms"] + 2.5 and g1["mean_safe_probes"] > 60
    assert g3["mean_unmet"] < g1["mean_unmet"] and g3["mean_high_fear_steps"] > hard["mean_high_fear_steps"]
    assert g3["mean_high_fear_steps"] < hard["mean_high_fear_steps"] + 0.7
    # E=.30/.50: gain1 partial relief at ~+2 cost; gain3 near hard relief at lower cost
    for e, frac in (("0.3", 0.7), ("0.5", 0.65)):
        row = sw[e]
        n, g1 = row["nocare"], row["soft_gain1"]
        assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * frac
        assert g1["mean_unmet"] < n["mean_unmet"] * 0.8
        assert g1["mean_harms"] < n["mean_harms"] + 2.5
        assert g1["mean_safe_probes"] > 60
    # E=.80 reference (matches previous fresh100 soft validation)
    d = sw["0.8"]
    n, hard, g1, g3 = (d[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    assert abs(n["mean_high_fear_steps"] - 11.05) < 0.05
    assert abs(g1["mean_high_fear_steps"] - 5.0) < 0.05 and abs(g3["mean_high_fear_steps"] - 1.86) < 0.05
    assert abs(hard["mean_high_fear_steps"] - 1.28) < 0.05
    assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
    print("fresh 100-seed fatigue relief-space test passed")


def test_severe_care_energy_validation_reproducible_and_rest_first():
    a = simulate_grounded_loop(seed=1003, steps=150, initial_energy=0.15, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    b = simulate_grounded_loop(seed=1003, steps=150, initial_energy=0.15, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=1.0)
    assert a == b
    assert a["actions"][:2] == ["rest", "rest"], a["actions"][:5]
    c = simulate_grounded_loop(seed=1009, steps=120, initial_energy=0.30, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded")
    assert c["actions"][0] == "rest", c["actions"][:5]
    assert c["low_energy_steps"] == 0 and c["crashes"] == 0
    print("severe care energy validation reproducibility/rest-first test passed")


if __name__ == "__main__":
    test_fresh_100_seed_severe_soft_fatigue_safety_and_cost_ordering()
    test_fresh_100_seed_fatigue_shrinks_relief_space_gain1_low_cost_partial()
    test_severe_care_energy_validation_reproducible_and_rest_first()
