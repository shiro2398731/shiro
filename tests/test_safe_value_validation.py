"""Tests for fresh 100-seed safe-alternative value boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_safe_value_validation import run_safe_value_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_safe_value_boundary_replicates_and_behavior_invariant():
    v = run_safe_value_validation()["safe_values"]
    low, mid, high = v["0.02"], v["0.12"], v["0.3"]
    for sn, row in v.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (sn, name)
        f, a, r = row["integrated"], row["adaptive_gate"], row["adaptive_recover"]
        assert a["mean_high_fear_steps"] < 1 and r["mean_high_fear_steps"] < 1
        assert a["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
        assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
        assert a["mean_harms"] < f["mean_harms"] and r["mean_harms"] < f["mean_harms"]
        assert a["mean_unmet_integral"] < f["mean_unmet_integral"] / 10
        assert a["mean_low_energy_steps"] <= f["mean_low_energy_steps"]
        assert a["mean_risky_explores"] < f["mean_risky_explores"]
        assert a["mean_safe_explores"] > f["mean_safe_explores"] + 10
        # reward value must not change action counts/caution/safety for non-value-aware policies
        for pol in ("integrated", "adaptive_gate", "adaptive_recover"):
            for other in (mid, high):
                for k in ("mean_risky_explores", "mean_safe_explores", "mean_caution", "mean_high_fear_steps", "mean_harms", "mean_unmet_integral"):
                    assert abs(row[pol][k] - other[pol][k]) < 1e-9, (sn, pol, k)
    # low-value safe: caution costs substantial novelty
    assert low["adaptive_gate"]["mean_novelty_total"] < low["integrated"]["mean_novelty_total"] - 2
    assert low["adaptive_recover"]["mean_novelty_total"] < low["integrated"]["mean_novelty_total"] - 1.5
    # default value: small positive novelty, not a loss
    assert mid["adaptive_gate"]["mean_novelty_total"] > mid["integrated"]["mean_novelty_total"]
    assert mid["adaptive_recover"]["mean_novelty_total"] > mid["integrated"]["mean_novelty_total"]
    assert mid["adaptive_gate"]["mean_novelty_total"] - mid["integrated"]["mean_novelty_total"] < 1
    # high-value safe: large novelty gain
    assert high["adaptive_gate"]["mean_novelty_total"] > high["integrated"]["mean_novelty_total"] + 4
    assert high["adaptive_recover"]["mean_novelty_total"] > high["integrated"]["mean_novelty_total"] + 3
    # net novelty benefit rises monotonically with safe value
    for name in ("adaptive_gate", "adaptive_recover"):
        deltas = [v[sn][name]["mean_novelty_total"] - v[sn]["integrated"]["mean_novelty_total"]
                  for sn in ("0.02", "0.12", "0.3")]
        assert all(b > a for a, b in zip(deltas, deltas[1:])), (name, deltas)
    print("fresh 100-seed safe-value boundary test passed")


def test_safe_value_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate", seed=83, steps=150, p_harm=0.45, safe_novelty=0.02)
    b = simulate_safety_exploration("adaptive_gate", seed=83, steps=150, p_harm=0.45, safe_novelty=0.02)
    assert a == b
    print("safe-value validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_safe_value_boundary_replicates_and_behavior_invariant()
    test_safe_value_validation_reproducible()
