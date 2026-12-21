"""Tests for fresh 100-seed severe graded care danger validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_care_danger_validation import run_severe_care_danger_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_severe_care_danger_default_no_relief_and_small_cost():
    sw = run_severe_care_danger_validation()["danger"]
    for ph in ("0.2", "0.45", "0.7"):
        dflt = sw[ph]["default"]
        for d in dflt.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, g, s6, s8 = (dflt[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
        assert abs(s8["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
        assert abs(s8["mean_unmet"] - n["mean_unmet"]) < 0.01
        assert 0.5 < s8["mean_harms"] - n["mean_harms"] < 6
        assert s8["mean_novelty"] > n["mean_novelty"] - 1.1
        assert s8["mean_safe_probes"] > n["mean_safe_probes"] / 3
        assert s8["mean_harms"] < g["mean_harms"]
        assert s8["mean_rests"] < g["mean_rests"] and s8["mean_cares"] < g["mean_cares"]
        if ph == "0.2":
            # low danger is the mildest premium: novelty slightly up, harms +~1, fewer safe probes/rests up
            assert s8["mean_novelty"] > n["mean_novelty"]
            assert s8["mean_harms"] < n["mean_harms"] + 2
            assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 5
        else:
            assert s8["mean_novelty"] < n["mean_novelty"] and s8["mean_novelty"] > g["mean_novelty"] + 0.8
            assert s8["mean_harms"] > n["mean_harms"] + 2
            assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30
            assert s8["mean_rests"] < g["mean_rests"] - 30
        # severe .8 costs a bit more than .6 but also reduces highF slightly more at F=.70 below
        assert s8["mean_harms"] > s6["mean_harms"]
        if ph != "0.2":
            assert s8["mean_novelty"] < s6["mean_novelty"]
    print("fresh 100-seed severe care danger default-premium test passed")


def test_fresh_100_seed_severe_care_danger_with_initial_fear_keeps_cost_advantage():
    sw = run_severe_care_danger_validation()["danger"]
    for ph in ("0.2", "0.45", "0.7"):
        f70 = sw[ph]["initial_fear_070"]
        for d in f70.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, g, s6, s8 = (f70[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
        # severe .8 matches/beats graded relief at every danger level while costing far less
        assert s8["mean_high_fear_steps"] <= g["mean_high_fear_steps"] + 0.05
        assert s8["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
        assert s8["mean_unmet"] <= g["mean_unmet"] + 0.01
        assert s8["mean_unmet"] < n["mean_unmet"] / 3
        assert s8["mean_harms"] < g["mean_harms"] - 0.5 and s8["mean_harms"] > n["mean_harms"] + 0.5
        assert s8["mean_novelty"] > g["mean_novelty"] - 0.1 and s8["mean_novelty"] < n["mean_novelty"] + 0.15
        assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 10 and s8["mean_safe_probes"] > 10
        assert s8["mean_rests"] < g["mean_rests"] and s8["mean_cares"] < g["mean_cares"] / 2
        # higher severe dose buys slightly better relief for slightly more cost
        assert s8["mean_high_fear_steps"] < s6["mean_high_fear_steps"]
        assert s8["mean_unmet"] < s6["mean_unmet"]
        assert s8["mean_harms"] > s6["mean_harms"]
        if ph != "0.2":
            assert s8["mean_novelty"] < s6["mean_novelty"]
        assert s8["mean_cares"] > s6["mean_cares"]
    print("fresh 100-seed severe care danger high-distress test passed")


def test_severe_danger_validation_reproducible():
    a = simulate_grounded_loop(seed=1009, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded")
    b = simulate_grounded_loop(seed=1009, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded")
    assert a == b
    print("severe care danger validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_severe_care_danger_default_no_relief_and_small_cost()
    test_fresh_100_seed_severe_care_danger_with_initial_fear_keeps_cost_advantage()
    test_severe_danger_validation_reproducible()
