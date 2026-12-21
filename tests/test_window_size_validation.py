"""Tests for fresh 100-seed window-size validation (secure-base toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_window_validation import run_window_validation  # noqa: E402
from src.L5_cognition.secure_base_exploration_research import simulate_secure_base  # noqa: E402


def test_fresh_100_seed_window_tradeoff_directions_and_corrections():
    w = run_window_validation()["windows"]
    k2, k4, k8, k12 = w["2"], w["4"], w["8"], w["12"]
    for row in w.values():
        for case in row.values():
            assert case["total_crashes"] == 0
    # reliable mid threat: large windows better than K4, K2 noisier
    mid = {k: row["reliable_mid"] for k, row in w.items()}
    for k in ("8", "12"):
        assert mid[k]["mean_low_energy_steps"] < mid["4"]["mean_low_energy_steps"]
        assert mid[k]["mean_high_fear_steps"] < mid["4"]["mean_high_fear_steps"]
        assert mid[k]["mean_unmet_integral"] < mid["4"]["mean_unmet_integral"]
        assert mid[k]["mean_self_soothes"] < mid["4"]["mean_self_soothes"]
    assert mid["12"]["mean_low_energy_steps"] < mid["2"]["mean_low_energy_steps"]
    assert mid["4"]["mean_low_energy_steps"] < mid["2"]["mean_low_energy_steps"]
    # reliable high threat: monotone improvement K2 -> K4 -> K8 -> K12
    high = {k: row["reliable_high"] for k, row in w.items()}
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_self_soothes"):
        vals = [high[str(k)][metric] for k in (2, 4, 8, 12)]
        assert all(b < a for a, b in zip(vals, vals[1:])), (metric, vals)
    nv = [high[str(k)]["mean_novelty_total"] for k in (2, 4, 8, 12)]
    assert all(b > a for a, b in zip(nv, nv[1:])), nv
    # down-shift: K2 fastest (40-seed 'K4 best' does NOT replicate); larger windows lag progressively
    down = {k: row["down_85_to_15"] for k, row in w.items()}
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral"):
        vals = [down[str(k)][metric] for k in (2, 4, 8, 12)]
        assert all(b > a for a, b in zip(vals, vals[1:])), (metric, vals)
    dnv = [down[str(k)]["mean_novelty_total"] for k in (2, 4, 8, 12)]
    assert all(b < a for a, b in zip(dnv, dnv[1:])), dnv
    # up-shift: mixed; K4 best lowE/highF/unmet, K2 only energy/novelty edge (not dominant)
    up = {k: row["up_15_to_85"] for k, row in w.items()}
    assert up["4"]["mean_low_energy_steps"] < up["2"]["mean_low_energy_steps"]
    assert up["4"]["mean_high_fear_steps"] < up["2"]["mean_high_fear_steps"]
    assert up["4"]["mean_unmet_integral"] < up["2"]["mean_unmet_integral"]
    assert up["4"]["mean_low_energy_steps"] < up["8"]["mean_low_energy_steps"] < up["12"]["mean_low_energy_steps"]
    assert up["2"]["mean_energy"] > up["4"]["mean_energy"]
    assert up["2"]["mean_high_fear_steps"] > up["8"]["mean_high_fear_steps"] > up["4"]["mean_high_fear_steps"]
    # unreliable: K4/K8/K12 close; K2 worse on low-energy/high-fear
    un = {k: row["unreliable_mid"] for k, row in w.items()}
    for k in ("4", "8", "12"):
        assert un[k]["mean_low_energy_steps"] < un["2"]["mean_low_energy_steps"]
        assert un[k]["mean_high_fear_steps"] < un["2"]["mean_high_fear_steps"]
    assert abs(un["8"]["mean_low_energy_steps"] - un["12"]["mean_low_energy_steps"]) < 0.01
    assert un["8"]["mean_novelty_total"] > un["4"]["mean_novelty_total"]
    print("fresh 100-seed window-size tradeoff test passed")


def test_window_validation_reproducible():
    a = simulate_secure_base("trust_window", seed=55, steps=150, p_care=0.85, p_threat=0.15, window_k=12)
    b = simulate_secure_base("trust_window", seed=55, steps=150, p_care=0.85, p_threat=0.15, window_k=12)
    assert a == b
    print("window validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_window_tradeoff_directions_and_corrections()
    test_window_validation_reproducible()
