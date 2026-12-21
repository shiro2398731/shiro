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


def test_scarcity_stress_tradeoff_and_safety_override_sensitivity():
    stress = dict(drift_e=0.035, drift_t=0.045, rest_e=0.11, soothe_e=0.07)
    f = summarize_need_runs("fixed", **stress)
    u = summarize_need_runs("urgency", **stress)
    # scarcity keeps both crash-free but urgency improves tension/unmet at
    # the cost of more low-energy steps (no free lunch).
    assert f["total_crashes"] == 0 and u["total_crashes"] == 0
    assert u["mean_tension"] < f["mean_tension"]
    assert u["mean_unmet_integral"] < f["mean_unmet_integral"]
    assert u["mean_low_energy_steps"] > f["mean_low_energy_steps"]
    # raising the urgency policy's safety override reduces low energy but
    # increases high-tension steps/unmet need: threshold tradeoff, not monotone optimum
    low = summarize_need_runs("urgency", safety_override=0.18, **stress)
    mid = summarize_need_runs("urgency", safety_override=0.35, **stress)
    hi = summarize_need_runs("urgency", safety_override=0.40, **stress)
    assert low["mean_low_energy_steps"] > mid["mean_low_energy_steps"] > hi["mean_low_energy_steps"]
    assert hi["mean_low_energy_steps"] == 0
    assert low["mean_high_tension_steps"] < mid["mean_high_tension_steps"] < hi["mean_high_tension_steps"]
    assert low["mean_unmet_integral"] < mid["mean_unmet_integral"] < hi["mean_unmet_integral"]
    print("scarcity tradeoff / safety override sensitivity test passed")


def test_adaptive_override_learns_recovery_and_has_limits():
    stress = dict(drift_e=0.035, drift_t=0.045, rest_e=0.11, soothe_e=0.07)
    base = summarize_need_runs("adaptive")
    scarce = summarize_need_runs("adaptive", **stress)
    scarce_urg = summarize_need_runs("urgency", **stress)
    fixed_stress = summarize_need_runs("fixed", **stress)
    # observed rest gain separates good vs poor recovery
    assert base["mean_rest_gain_ema"] > scarce["mean_rest_gain_ema"] + 0.05
    # adaptive raises safety floor in poor-recovery regime: lowers low-energy
    # steps vs fixed override .18, without crashing; still > conservative .35
    fixed35 = summarize_need_runs("urgency", safety_override=0.35, **stress)
    assert base["total_crashes"] == 0 and scarce["total_crashes"] == 0
    assert scarce["mean_low_energy_steps"] < scarce_urg["mean_low_energy_steps"]
    assert scarce["mean_low_energy_steps"] > fixed35["mean_low_energy_steps"]
    assert scarce["mean_tension"] < fixed_stress["mean_tension"]
    # high action-cost regime: recovery EMA is unchanged, so adaptive gain
    # doesn't address energy loss from costly soothe/explore actions
    cost = dict(explore_e=0.20, soothe_e=0.08, drift_e=0.03)
    adaptive_cost = summarize_need_runs("adaptive", **cost)
    urg_cost = summarize_need_runs("urgency", **cost)
    urg35_cost = summarize_need_runs("urgency", safety_override=0.35, **cost)
    assert abs(adaptive_cost["mean_low_energy_steps"] - urg_cost["mean_low_energy_steps"]) < 0.05
    assert adaptive_cost["mean_low_energy_steps"] > urg35_cost["mean_low_energy_steps"]
    print("adaptive recovery override test passed")


if __name__ == "__main__":
    test_action_choices_use_numeric_state_only()
    test_urgency_vs_fixed_summary_and_paired_robustness()
    test_limit_high_tension_steps_not_strictly_lower_every_metric()
    test_scarcity_stress_tradeoff_and_safety_override_sensitivity()
    test_adaptive_override_learns_recovery_and_has_limits()
