"""Tests for fresh 100-seed severe-only graded care validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_care_validation import run_severe_care_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_severe_only_care_keeps_much_more_protection_at_lower_cost():
    c = run_severe_care_validation()["configs"]
    for row in c.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    dflt = c["default"]
    n, g, s6, s8 = (dflt[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    # default: little distress to relieve; severe still costs but far less than full graded and keeps most safe probes
    assert abs(s8["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
    assert abs(s8["mean_unmet"] - n["mean_unmet"]) < 0.002
    assert 2 < s8["mean_harms"] - n["mean_harms"] < 5
    assert 0.3 < n["mean_novelty"] - s8["mean_novelty"] < 0.6
    assert s8["mean_safe_probes"] > n["mean_safe_probes"] / 2
    assert s8["mean_harms"] < g["mean_harms"] - 5
    assert s8["mean_novelty"] > g["mean_novelty"] + 0.8
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30
    assert s8["mean_rests"] < g["mean_rests"] - 50
    assert 25 < s8["mean_cares"] < 40
    f70 = c["initial_fear_070"]
    n, g, s6, s8 = (f70[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    assert s8["mean_high_fear_steps"] < g["mean_high_fear_steps"] and s8["mean_high_fear_steps"] < 2
    assert n["mean_high_fear_steps"] - s8["mean_high_fear_steps"] > 8
    assert s8["mean_unmet"] < g["mean_unmet"] and n["mean_unmet"] - s8["mean_unmet"] > 0.45
    assert s8["mean_harms"] > n["mean_harms"] + 2 and s8["mean_harms"] < g["mean_harms"] - 5
    assert s8["mean_novelty"] > g["mean_novelty"] + 1 and s8["mean_novelty"] < n["mean_novelty"]
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30 and s8["mean_safe_probes"] > 45
    assert s8["mean_rests"] < g["mean_rests"] - 50 and s8["mean_rests"] > n["mean_rests"]
    assert s8["mean_cares"] < g["mean_cares"] / 3
    f90 = c["initial_fear_090"]
    n, g, s6, s8 = (f90[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    assert s8["mean_high_fear_steps"] < 5.5 and s8["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
    assert s8["mean_unmet"] < 0.6 and s8["mean_unmet"] < n["mean_unmet"] / 5
    assert abs(s8["mean_high_fear_steps"] - g["mean_high_fear_steps"]) < 0.6
    assert s8["mean_harms"] < g["mean_harms"] - 5 and s8["mean_harms"] > n["mean_harms"] + 2
    assert s8["mean_novelty"] > g["mean_novelty"] + 1 and s8["mean_novelty"] < n["mean_novelty"]
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30 and s8["mean_safe_probes"] > 45
    assert s8["mean_rests"] < g["mean_rests"] - 50
    assert s8["mean_cares"] < g["mean_cares"] / 3
    for key in ("initial_fear_070", "initial_fear_090"):
        a, b = c[key]["severe_06"], c[key]["severe_08"]
        assert b["mean_high_fear_steps"] < a["mean_high_fear_steps"]
        assert b["mean_unmet"] < a["mean_unmet"]
        assert b["mean_harms"] > a["mean_harms"] and b["mean_novelty"] < a["mean_novelty"]
        assert b["mean_cares"] > a["mean_cares"]
    print("fresh 100-seed severe-only graded care test passed")


def test_severe_care_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded")
    b = simulate_grounded_loop(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.80, care_mode="severe_graded")
    assert a == b
    print("severe care validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_severe_only_care_keeps_much_more_protection_at_lower_cost()
    test_severe_care_validation_reproducible()
