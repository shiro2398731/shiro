"""Tests for fresh 100-seed severe threshold sweep validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_threshold_validation import run_severe_threshold_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_threshold_sweep_premium_shrinks_and_sweet_spot_then_breaks():
    out = run_severe_threshold_validation()["configs"]
    ths = ["0.6", "0.65", "0.7", "0.75"]
    for row in out.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    dflt = {t: out[t]["default"] for t in ths}
    for key in ("mean_harms", "mean_cares", "mean_rests"):
        vals = [dflt[t][key] for t in ths]
        assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    for key in ("mean_novelty", "mean_safe_probes"):
        vals = [dflt[t][key] for t in ths]
        assert all(b > a for a, b in zip(vals, vals[1:])), (key, vals)
    for t in ths:
        assert abs(dflt[t]["mean_high_fear_steps"] - 0.24) < 0.02
        assert abs(dflt[t]["mean_unmet"] - 0.002) < 0.005
    # F.70: .65 weakly dominates .60 (same or slightly better relief, lower cost, more novelty/safe probing)
    f70 = {t: out[t]["initial_fear_070"] for t in ths}
    a, b = f70["0.6"], f70["0.65"]
    assert b["mean_high_fear_steps"] <= a["mean_high_fear_steps"] + 0.02
    assert b["mean_unmet"] <= a["mean_unmet"] + 0.002
    assert b["mean_harms"] < a["mean_harms"] and b["mean_rests"] < a["mean_rests"] and b["mean_cares"] < a["mean_cares"]
    assert b["mean_novelty"] > a["mean_novelty"] and b["mean_safe_probes"] > a["mean_safe_probes"]
    assert b["mean_explores"] < a["mean_explores"] and b["mean_avoids"] > a["mean_avoids"]
    assert f70["0.7"]["mean_high_fear_steps"] > 1.8 and f70["0.75"]["mean_high_fear_steps"] > 6
    assert f70["0.75"]["mean_high_fear_steps"] > f70["0.7"]["mean_high_fear_steps"]
    assert f70["0.75"]["mean_harms"] < f70["0.7"]["mean_harms"]
    # F.90: .60/.65 keep strong relief; .65 trades a small high-fear rise for lower cost; .70/.75 lose relief badly
    f90 = {t: out[t]["initial_fear_090"] for t in ths}
    a, b = f90["0.6"], f90["0.65"]
    assert a["mean_high_fear_steps"] < 5.1 and b["mean_high_fear_steps"] < 5.5
    assert abs(b["mean_high_fear_steps"] - a["mean_high_fear_steps"]) < 0.5
    assert b["mean_unmet"] <= a["mean_unmet"] + 0.01 and b["mean_unmet"] < 0.6
    assert b["mean_harms"] < a["mean_harms"] - 0.5 and b["mean_rests"] < a["mean_rests"] - 5
    assert b["mean_cares"] < a["mean_cares"] - 3 and b["mean_novelty"] > a["mean_novelty"] + 0.05
    assert b["mean_safe_probes"] > a["mean_safe_probes"] + 3
    assert f90["0.7"]["mean_high_fear_steps"] > 8 and f90["0.75"]["mean_high_fear_steps"] > 8
    assert f90["0.75"]["mean_harms"] < f90["0.7"]["mean_harms"]
    assert f90["0.75"]["mean_cares"] < f90["0.7"]["mean_cares"]
    print("fresh 100-seed severe threshold sweep test passed")


def test_severe_threshold_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_care_available=0.80,
                               care_mode="severe_graded", severe_fc_threshold=0.65,
                               severe_tension_threshold=0.85)
    b = simulate_grounded_loop(seed=1007, steps=150, initial_care_available=0.80,
                               care_mode="severe_graded", severe_fc_threshold=0.65,
                               severe_tension_threshold=0.85)
    assert a == b
    print("severe threshold validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_threshold_sweep_premium_shrinks_and_sweet_spot_then_breaks()
    test_severe_threshold_validation_reproducible()
