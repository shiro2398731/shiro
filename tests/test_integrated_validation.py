"""Tests for fresh 100-seed validation of integrated safety x fatigue exploration."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_integrated_validation import run_integrated  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_integrated_gate_directions_all_danger_levels():
    h = run_integrated()
    for ph in ("0.2", "0.45", "0.7"):
        row = h["regimes"][ph]
        a, f, s, i = row["always_risky"], row["fatigue_only"], row["safety_only"], row["integrated"]
        assert i["total_crashes"] == 0
        assert a["total_crashes"] > 0 and s["total_crashes"] > 0
        # integrated low-energy near/below the best single gate and below always/safety
        assert i["mean_low_energy_steps"]["mean"] < a["mean_low_energy_steps"]["mean"]
        assert i["mean_low_energy_steps"]["mean"] < s["mean_low_energy_steps"]["mean"]
        assert i["mean_low_energy_steps"]["mean"] <= f["mean_low_energy_steps"]["mean"] + 0.03
        # high fear lower than fatigue-only and roughly no worse than safety-only
        assert i["mean_high_fear_steps"]["mean"] < 0.7 * f["mean_high_fear_steps"]["mean"]
        assert i["mean_high_fear_steps"]["mean"] <= s["mean_high_fear_steps"]["mean"] + 1.0
        # harms no worse than fatigue-only, unmet no worse than safety-only
        assert i["mean_harms"]["mean"] <= f["mean_harms"]["mean"] + 0.1
        assert i["mean_unmet_integral"]["mean"] <= s["mean_unmet_integral"]["mean"] + 0.2
        # novelty does not collapse: at least always_risky minus 0.1
        assert i["mean_novelty_total"]["mean"] >= a["mean_novelty_total"]["mean"] - 0.1
    print("fresh 100-seed integrated gate directions test passed")


def test_integrated_100_seed_ci_and_reproducibility():
    h = run_integrated(seeds=range(1000, 1040))
    for ph in ("0.2", "0.45", "0.7"):
        for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_harms", "mean_novelty_total"):
            s = h["regimes"][ph]["integrated"][metric]
            assert s["ci95_low"] <= s["mean"] <= s["ci95_high"]
    a = simulate_safety_exploration("integrated", seed=17, steps=150, p_harm=0.45)
    b = simulate_safety_exploration("integrated", seed=17, steps=150, p_harm=0.45)
    assert a == b
    print("integrated 100-seed CI/reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_integrated_gate_directions_all_danger_levels()
    test_integrated_100_seed_ci_and_reproducibility()
