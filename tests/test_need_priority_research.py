"""Tests for isolated urgency-weighted need arbitration toy (not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.need_priority_research import (  # noqa: E402
    NeedState, choose_action, simulate_need_priority, summarize_need_runs,
)


def test_action_choices_use_numeric_state_only():
    assert choose_action(NeedState(energy=0.10), "fixed") == "rest"
    assert choose_action(NeedState(energy=0.10), "urgency") == "rest"  # safety override
    assert choose_action(NeedState(energy=0.9, tension=0.9, curiosity=0.1), "fixed") == "soothe"
    assert choose_action(NeedState(energy=0.9, tension=0.9, curiosity=0.1), "urgency") == "soothe"
    assert choose_action(NeedState(energy=0.9, tension=0.1, curiosity=0.9), "fixed") == "explore"
    assert choose_action(NeedState(energy=0.9, tension=0.1, curiosity=0.9), "urgency") == "explore"
    print("need priority numeric decision test passed")


def test_urgency_vs_fixed_summary_and_paired_robustness():
    f = summarize_need_runs("fixed")
    u = summarize_need_runs("urgency")
    assert f["total_crashes"] == 0 and u["total_crashes"] == 0
    assert u["mean_tension"] < f["mean_tension"]
    assert u["mean_unmet_integral"] < f["mean_unmet_integral"]
    assert u["mean_energy"] > f["mean_energy"]
    # low-energy steps are small in both (fixed 0, urgency ~0.05); no claim of strict <=
    assert u["mean_low_energy_steps"] < 0.5 and f["mean_low_energy_steps"] < 0.5
    assert abs(u["mean_explores"] - f["mean_explores"]) <= 3.0
    fixed = [simulate_need_priority("fixed", s) for s in range(20)]
    urg = [simulate_need_priority("urgency", s) for s in range(20)]
    assert all(b.tension < a.tension for a, b in zip(fixed, urg))       # 20/20 lower final tension
    assert all(b.unmet_integral <= a.unmet_integral for a, b in zip(fixed, urg))
    assert sum(b.energy >= a.energy for a, b in zip(fixed, urg)) >= 18   # 18/20 higher final energy
    # same seed reproduces same trajectory
    assert simulate_need_priority("urgency", 7).__dict__ == simulate_need_priority("urgency", 7).__dict__
    print("urgency arbitration paired robustness test passed")


def test_limit_high_tension_steps_not_strictly_lower_every_metric():
    f = summarize_need_runs("fixed")
    u = summarize_need_runs("urgency")
    # benign abundance regime: both have zero crashes; urgency can have slightly
    # more brief high-tension steps (mean .1 vs 0), so no universal dominance claim.
    assert u["mean_high_tension_steps"] > f["mean_high_tension_steps"]
    assert u["mean_high_tension_steps"] < 0.5
    print("urgency arbitration tradeoff/limit test passed")


if __name__ == "__main__":
    test_action_choices_use_numeric_state_only()
    test_urgency_vs_fixed_summary_and_paired_robustness()
    test_limit_high_tension_steps_not_strictly_lower_every_metric()
