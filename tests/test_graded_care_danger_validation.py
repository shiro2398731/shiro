"""Tests for fresh 100-seed graded care danger-boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_graded_care_danger_validation import run_graded_care_danger_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_graded_care_danger_ends_default_start():
    out = run_graded_care_danger_validation()
    levels = ["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"]
    for ph in ("0.2", "0.7"):
        for d in out["default"][ph].values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            assert d["mean_high_fear_steps"] < 1
    low = out["default"]["0.2"]
    for key, direction in (("mean_safe_probes", -1), ("mean_cares", 1), ("mean_rests", 1),
                           ("mean_explores", 1), ("mean_avoids", -1)):
        vals = [low[x][key] for x in levels]
        if direction > 0:
            assert all(b > a for a, b in zip(vals, vals[1:])), (key, vals)
        else:
            assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    harms_low = [low[x]["mean_harms"] for x in levels]
    assert all(b >= a for a, b in zip(harms_low, harms_low[1:])), harms_low
    assert low["1.0"]["mean_harms"] > low["0.0"]["mean_harms"] + 1
    assert low["1.0"]["mean_safe_probes"] == 0 and low["0.0"]["mean_safe_probes"] > 20
    assert low["1.0"]["mean_rests"] > low["0.0"]["mean_rests"] + 60
    assert low["1.0"]["mean_novelty"] <= low["0.0"]["mean_novelty"] + 0.06
    assert low["0.0"]["mean_novelty"] - low["1.0"]["mean_novelty"] < 0.06
    assert low["0.0"]["mean_high_fear_steps"] <= 0.02 and low["1.0"]["mean_unmet"] < 0.001
    high = out["default"]["0.7"]
    for key, direction in (("mean_harms", 1), ("mean_novelty", -1), ("mean_safe_probes", -1),
                           ("mean_rests", 1), ("mean_explores", 1), ("mean_cares", 1)):
        vals = [high[x][key] for x in levels]
        if direction > 0:
            assert all(b > a for a, b in zip(vals, vals[1:])), (key, vals)
        else:
            assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    assert high["1.0"]["mean_harms"] > high["0.0"]["mean_harms"] + 20
    assert high["0.0"]["mean_novelty"] - high["1.0"]["mean_novelty"] > 3.5
    assert high["1.0"]["mean_safe_probes"] == 0 and high["0.0"]["mean_safe_probes"] > 80
    assert high["0.0"]["mean_rests"] > 40 and high["1.0"]["mean_rests"] > high["0.0"]["mean_rests"] + 100
    # no net relief at full care: high-fear ends where it started, unmet already near zero
    assert high["1.0"]["mean_high_fear_steps"] >= high["0.0"]["mean_high_fear_steps"] - 0.02
    assert high["1.0"]["mean_high_fear_steps"] < 0.7
    assert high["0.0"]["mean_unmet"] < 0.01 and high["1.0"]["mean_unmet"] <= high["0.0"]["mean_unmet"]
    # higher danger => more harm and less novelty at full care
    assert low["1.0"]["mean_harms"] < high["1.0"]["mean_harms"]
    assert low["1.0"]["mean_novelty"] > high["1.0"]["mean_novelty"]
    print("fresh 100-seed graded care danger-boundary test passed")


def test_graded_care_danger_validation_reproducible():
    a = simulate_grounded_loop(seed=1003, steps=150, p_harm=0.70, initial_care_available=0.60,
                               care_mode="graded_probability")
    b = simulate_grounded_loop(seed=1003, steps=150, p_harm=0.70, initial_care_available=0.60,
                               care_mode="graded_probability")
    assert a == b
    print("graded care danger validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_graded_care_danger_ends_default_start()
    test_graded_care_danger_validation_reproducible()
