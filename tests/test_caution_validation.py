"""Tests for fresh 100-seed adaptive caution gate validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_caution_validation import run_caution_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_adaptive_caution_replicates_with_low_danger_novelty_cost():
    r = run_caution_validation()["regimes"]
    for ph, row in r.items():
        fixed, adapt = row["integrated"], row["adaptive_gate"]
        assert fixed["total_crashes"] == 0 and adapt["total_crashes"] == 0, ph
        assert adapt["mean_high_fear_steps"] < 1.0, ph
        assert adapt["mean_high_fear_steps"] < fixed["mean_high_fear_steps"] / 5, ph
        assert adapt["mean_harms"] < fixed["mean_harms"], ph
        assert adapt["mean_low_energy_steps"] <= fixed["mean_low_energy_steps"] + 0.02, ph
        assert adapt["mean_unmet_integral"] < fixed["mean_unmet_integral"] / 5, ph
        assert adapt["mean_risky_explores"] < fixed["mean_risky_explores"], ph
        assert adapt["mean_safe_explores"] > fixed["mean_safe_explores"] + 10, ph
        assert adapt["mean_novelty_total"] > fixed["mean_novelty_total"] - 0.5, ph
    # low danger pays a small novelty cost; moderate/high danger actually increase novelty
    low = r["0.2"]
    assert low["adaptive_gate"]["mean_novelty_total"] < low["integrated"]["mean_novelty_total"]
    assert low["integrated"]["mean_novelty_total"] - low["adaptive_gate"]["mean_novelty_total"] < 0.5
    for ph in ("0.45", "0.7"):
        assert r[ph]["adaptive_gate"]["mean_novelty_total"] > r[ph]["integrated"]["mean_novelty_total"]
    print("fresh 100-seed adaptive caution validation test passed")


def test_caution_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate", seed=71, steps=150, p_harm=0.45)
    b = simulate_safety_exploration("adaptive_gate", seed=71, steps=150, p_harm=0.45)
    assert a == b
    print("caution validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_adaptive_caution_replicates_with_low_danger_novelty_cost()
    test_caution_validation_reproducible()
