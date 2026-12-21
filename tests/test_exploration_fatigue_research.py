"""Tests for isolated exploration fatigue+satiety candidate (toy only, not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.exploration_fatigue_research import (  # noqa: E402
    simulate_exploration_fatigue, should_explore, ExplorationState,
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


if __name__ == "__main__":
    test_always_explore_overexhausts()
    test_either_single_guard_is_insufficient()
    test_quality_tradeoff_and_numeric_decision_only()
