"""Tests for isolated exploration fatigue+satiety candidate (toy only, not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.exploration_fatigue_research import (  # noqa: E402
    simulate_exploration_fatigue, simulate_exploration_stochastic,
    sweep_exploration_stochastic, sweep_initial_energies, should_explore, ExplorationState,
)


def test_always_explore_overexhausts():
    s = simulate_exploration_fatigue("always_explore")
    assert s.explores == 240 and s.rests == 0
    assert s.crashes > 0 and s.low_energy_steps > 200
    assert s.energy == 0.0
    print("always-explore overexhaustion test passed")


def test_either_single_guard_is_insufficient():
    e = simulate_exploration_fatigue("energy_only")
    c = simulate_exploration_fatigue("curiosity_only")
    both = simulate_exploration_fatigue("fatigue_satiety")
    assert e.low_energy_steps > 0 and e.crashes == 0 and e.energy < 0.4
    assert c.crashes > 0 and c.low_energy_steps > 0
    assert both.crashes == 0 and both.low_energy_steps < min(e.low_energy_steps, c.low_energy_steps)
    assert both.energy >= 0.8 and both.explores > 50 and both.rests > 100
    print("single-guard insufficiency / combined safety test passed")


def test_quality_tradeoff_and_numeric_decision_only():
    a = simulate_exploration_fatigue("always_explore")
    both = simulate_exploration_fatigue("fatigue_satiety")
    assert both.novelty_total > 0 and both.novelty_total < a.novelty_total
    # decision helper only sees numeric state and policy name (opaque keys absent)
    s = ExplorationState(energy=0.25, curiosity=1.0)
    assert should_explore(s, "energy_only") is False
    assert should_explore(s, "curiosity_only") is True
    assert should_explore(s, "fatigue_satiety") is False
    print("quality tradeoff / numeric-state decision test passed")


def test_multiseed_noisy_sweep_combined_guard_has_best_safety():
    a = sweep_exploration_stochastic("always_explore")
    e = sweep_exploration_stochastic("energy_only")
    c = sweep_exploration_stochastic("curiosity_only")
    both = sweep_exploration_stochastic("fatigue_satiety")
    assert a["total_crashes"] > 0 and a["mean_low_energy_steps"] > 200
    assert e["total_crashes"] == 0 and e["mean_low_energy_steps"] > 0
    assert c["total_crashes"] > 0 and c["mean_low_energy_steps"] > 0
    assert both["total_crashes"] == 0
    assert both["mean_low_energy_steps"] < min(e["mean_low_energy_steps"], c["mean_low_energy_steps"])
    assert both["mean_final_energy"] >= 0.9 and both["mean_explores"] > 50 and both["mean_rests"] > 100
    assert both["mean_novelty_total"] > 0 and both["mean_novelty_total"] < a["mean_novelty_total"]
    print("multiseed noisy sweep safety test passed")


def test_multiseed_threshold_sensitivity_tradeoff():
    low = sweep_exploration_stochastic("fatigue_satiety", energy_threshold=0.30)
    mid = sweep_exploration_stochastic("fatigue_satiety", energy_threshold=0.40)
    high = sweep_exploration_stochastic("fatigue_satiety", energy_threshold=0.50)
    assert low["mean_low_energy_steps"] > mid["mean_low_energy_steps"] > high["mean_low_energy_steps"]
    assert high["total_crashes"] == 0 and mid["total_crashes"] == 0
    assert low["mean_final_energy"] < mid["mean_final_energy"]
    assert low["mean_novelty_total"] >= high["mean_novelty_total"]
    # single-seed stochastic helper is deterministic for a fixed seed
    s1 = simulate_exploration_stochastic("fatigue_satiety", seed=7)
    s2 = simulate_exploration_stochastic("fatigue_satiety", seed=7)
    assert s1 == s2
    print("multiseed threshold sensitivity test passed")


def test_initial_energy_regimes_robustness_and_limits():
    energies = (0.15, 0.25, 0.40, 0.60, 0.80)
    a = sweep_initial_energies("always_explore", energies)
    e = sweep_initial_energies("energy_only", energies)
    c = sweep_initial_energies("curiosity_only", energies)
    both = sweep_initial_energies("fatigue_satiety", energies)
    for x in energies:
        assert a[x]["total_crashes"] > 0
        assert e[x]["total_crashes"] == 0 and e[x]["mean_low_energy_steps"] > 10
        assert both[x]["total_crashes"] == 0
        assert both[x]["mean_low_energy_steps"] < 2.5
        assert both[x]["mean_low_energy_steps"] < e[x]["mean_low_energy_steps"]
    # at low/mid initial energy, curiosity-only still crashes in noisy runs
    for x in (0.15, 0.25, 0.40, 0.60):
        assert c[x]["total_crashes"] > 0
    # at high initial energy, curiosity-only also survives; advantage shrinks
    assert c[0.80]["total_crashes"] == 0
    assert abs(both[0.80]["mean_novelty_total"] - c[0.80]["mean_novelty_total"]) < 0.2
    print("initial energy robustness/limits test passed")


if __name__ == "__main__":
    test_always_explore_overexhausts()
    test_either_single_guard_is_insufficient()
    test_quality_tradeoff_and_numeric_decision_only()
    test_multiseed_noisy_sweep_combined_guard_has_best_safety()
    test_multiseed_threshold_sensitivity_tradeoff()
    test_initial_energy_regimes_robustness_and_limits()
