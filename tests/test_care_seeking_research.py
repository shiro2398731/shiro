"""Tests for isolated care-seeking vs self-soothing trust toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.care_seeking_research import simulate_care_seeking, summarize_care_seeking  # noqa: E402


def test_reliable_and_unreliable_caregiver():
    rel = {p: summarize_care_seeking(p, p_care=0.85) for p in ("always_self", "always_seek", "trust")}
    assert rel["trust"]["mean_fear"] < rel["always_self"]["mean_fear"]
    assert rel["trust"]["mean_seeks"] > 20 and rel["trust"]["mean_care_successes"] > 20
    assert rel["trust"]["total_crashes"] == 0 and rel["trust"]["mean_high_fear_steps"] == 0
    unrel = {p: summarize_care_seeking(p, p_care=0.15) for p in ("always_self", "always_seek", "trust")}
    # always seeking an unreliable caregiver is disastrous; trust learns to self-soothe
    assert unrel["always_seek"]["mean_high_fear_steps"] > 100
    assert unrel["always_seek"]["mean_low_energy_steps"] > 20
    assert unrel["trust"]["total_crashes"] == 0 and unrel["trust"]["mean_low_energy_steps"] < 0.5
    assert unrel["trust"]["mean_high_fear_steps"] < 1 and unrel["trust"]["mean_unmet_integral"] < 0.2
    assert unrel["trust"]["mean_seeks"] < 15 and unrel["trust"]["mean_self_soothes"] > 50
    print("care seeking reliable/unreliable test passed")


def test_caregiver_switch_down_adaptation_and_switch_up_lockin():
    down = {p: summarize_care_seeking(p, p_care=0.85, switch_to=0.15) for p in ("always_self", "always_seek", "trust")}
    # reliable -> unreliable: trust adapts, always_seek deteriorates badly
    assert down["always_seek"]["mean_high_fear_steps"] > 100 and down["always_seek"]["mean_low_energy_steps"] > 20
    assert down["trust"]["total_crashes"] == 0
    assert down["trust"]["mean_high_fear_steps"] < max(20, 0.2 * down["always_seek"]["mean_high_fear_steps"])
    assert down["trust"]["mean_unmet_integral"] < down["always_seek"]["mean_unmet_integral"] / 5
    assert down["trust"]["mean_seeks"] > 10 and down["trust"]["mean_self_soothes"] > 20
    # unreliable -> reliable: trust fails to re-discover available care (lock-in limitation)
    up = {p: summarize_care_seeking(p, p_care=0.15, switch_to=0.85) for p in ("always_self", "always_seek", "trust")}
    assert up["trust"]["mean_seeks"] < 20 and up["trust"]["mean_self_soothes"] > 50
    assert up["trust"]["mean_fear"] > up["always_seek"]["mean_fear"] + 0.02
    assert up["trust"]["total_crashes"] == 0
    # reproducibility
    assert simulate_care_seeking("trust", seed=5, steps=120).__dict__ == simulate_care_seeking("trust", seed=5, steps=120).__dict__
    print("care seeking adaptation/lock-in test passed")


if __name__ == "__main__":
    test_reliable_and_unreliable_caregiver()
    test_caregiver_switch_down_adaptation_and_switch_up_lockin()
