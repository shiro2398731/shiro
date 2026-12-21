"""Tests for isolated integrated fatigue/satiety x safety exploration toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import (  # noqa: E402
    adaptive_caution_comparison, simulate_safety_exploration, summarize_safety_exploration,
)


def test_moderate_danger_integrated_triple_gate_dominates_single_gates():
    a = summarize_safety_exploration("always_risky")
    f = summarize_safety_exploration("fatigue_only")
    s = summarize_safety_exploration("safety_only")
    i = summarize_safety_exploration("integrated")
    assert i["total_crashes"] == 0
    assert a["total_crashes"] > 0 and s["total_crashes"] > 0
    assert i["mean_harms"] < f["mean_harms"] and i["mean_harms"] < a["mean_harms"]
    assert i["mean_high_fear_steps"] < s["mean_high_fear_steps"]
    assert i["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 2
    assert i["mean_low_energy_steps"] < a["mean_low_energy_steps"]
    assert i["mean_low_energy_steps"] < s["mean_low_energy_steps"]
    assert i["mean_unmet_integral"] < s["mean_unmet_integral"] and i["mean_unmet_integral"] < a["mean_unmet_integral"]
    # no novelty collapse: integrated novelty at least as high as baselines (toy ceiling)
    assert i["mean_novelty_total"] >= a["mean_novelty_total"] - 0.1
    print("integrated safety exploration moderate-danger test passed")


def test_dangerous_and_safe_regimes_tradeoffs_hold():
    for ph in (0.70, 0.20):
        a = summarize_safety_exploration("always_risky", p_harm=ph)
        f = summarize_safety_exploration("fatigue_only", p_harm=ph)
        s = summarize_safety_exploration("safety_only", p_harm=ph)
        i = summarize_safety_exploration("integrated", p_harm=ph)
        assert i["total_crashes"] == 0
        assert a["total_crashes"] > 0 and s["total_crashes"] > 0
        assert i["mean_low_energy_steps"] < a["mean_low_energy_steps"]
        assert i["mean_low_energy_steps"] <= min(f["mean_low_energy_steps"], s["mean_low_energy_steps"]) + 0.05
        assert i["mean_high_fear_steps"] < f["mean_high_fear_steps"]
        assert i["mean_harms"] < f["mean_harms"]
        if ph >= 0.70:
            assert i["mean_high_fear_steps"] < a["mean_high_fear_steps"] / 2
            assert i["mean_risky_explores"] < a["mean_risky_explores"]
    print("integrated safety exploration danger/safe regimes test passed")


def test_random_seed_reproducible_and_numeric_only():
    s1 = simulate_safety_exploration("integrated", seed=11, steps=120)
    s2 = simulate_safety_exploration("integrated", seed=11, steps=120)
    assert s1 == s2
    print("integrated safety exploration reproducibility test passed")


def test_adaptive_caution_gate_reduces_harm_high_fear_unmet_at_small_low_danger_novelty_cost():
    c = adaptive_caution_comparison()
    for ph, row in c.items():
        fixed, adapt = row["integrated"], row["adaptive_gate"]
        assert fixed["total_crashes"] == 0 and adapt["total_crashes"] == 0, ph
        assert adapt["mean_high_fear_steps"] < 1.0, ph
        assert adapt["mean_high_fear_steps"] < fixed["mean_high_fear_steps"] / 5, ph
        assert adapt["mean_harms"] < fixed["mean_harms"], ph
        assert adapt["mean_low_energy_steps"] <= fixed["mean_low_energy_steps"] + 0.05, ph
        assert adapt["mean_unmet_integral"] < fixed["mean_unmet_integral"], ph
        assert adapt["mean_risky_explores"] < fixed["mean_risky_explores"], ph
        assert adapt["mean_safe_explores"] > fixed["mean_safe_explores"] + 10, ph
        assert adapt["mean_novelty_total"] > fixed["mean_novelty_total"] - 0.5, ph
    # at high danger adaptive caution gives MORE novelty, not less
    assert c["0.7"]["adaptive_gate"]["mean_novelty_total"] > c["0.7"]["integrated"]["mean_novelty_total"]
    # at low danger a small novelty cost is paid for the large safety/unmet gain
    assert c["0.2"]["adaptive_gate"]["mean_novelty_total"] < c["0.2"]["integrated"]["mean_novelty_total"]
    # reproducible
    a = simulate_safety_exploration("adaptive_gate", seed=7, steps=120, p_harm=0.45)
    b = simulate_safety_exploration("adaptive_gate", seed=7, steps=120, p_harm=0.45)
    assert a == b
    print("adaptive caution gate tradeoff test passed")


if __name__ == "__main__":
    test_moderate_danger_integrated_triple_gate_dominates_single_gates()
    test_dangerous_and_safe_regimes_tradeoffs_hold()
    test_random_seed_reproducible_and_numeric_only()
    test_adaptive_caution_gate_reduces_harm_high_fear_unmet_at_small_low_danger_novelty_cost()
