"""Tests for fresh 100-seed care-seeking/trust-window validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_care_validation import run_care_validation  # noqa: E402
from src.L5_cognition.care_seeking_research import simulate_care_seeking  # noqa: E402


def test_fresh_100_seed_care_window_tradeoffs_and_upward_recovery():
    h = run_care_validation()
    c = h["cases"]
    reli = c["reliable"]; unrel = c["unreliable"]; down = c["down_85_to_15"]; up = c["up_15_to_85"]
    # all trust/window policies stay non-crashed; always_seek pays in bad regimes
    for case in c.values():
        for name in ("all_history", "window_2", "window_4", "window_8"):
            assert case[name]["total_crashes"] == 0
            if name != "all_history":
                assert case[name]["mean_low_energy_steps"] == 0
    assert unrel["always_seek"]["mean_high_fear_steps"] > 100 and unrel["always_seek"]["mean_low_energy_steps"] > 20
    assert down["always_seek"]["mean_high_fear_steps"] > 100 and down["always_seek"]["mean_low_energy_steps"] > 20
    assert up["always_seek"]["mean_high_fear_steps"] > 100 and up["always_seek"]["mean_low_energy_steps"] > 20
    # reliable steady state: smaller windows are noisier and self-soothe more
    assert reli["all_history"]["mean_fear"] < reli["window_4"]["mean_fear"] < reli["window_2"]["mean_fear"]
    assert reli["window_2"]["mean_self_soothes"] > reli["window_4"]["mean_self_soothes"] > reli["all_history"]["mean_self_soothes"]
    # down shift: K4 nearly clean adaptation, far better than all-history
    assert down["all_history"]["mean_high_fear_steps"] > 5
    assert down["window_4"]["mean_high_fear_steps"] < 0.1 and down["window_4"]["mean_unmet_integral"] < 0.05
    assert down["window_4"]["mean_high_fear_steps"] < down["all_history"]["mean_high_fear_steps"] / 5
    # up shift: window2 nearly matches always_seek overall fear without the huge suffering;
    # window4 improves over all-history but remains worse than always_seek by >=.01
    assert up["window_2"]["mean_fear"] <= up["always_seek"]["mean_fear"] + 0.005
    assert up["window_2"]["mean_high_fear_steps"] == 0 and up["window_2"]["mean_low_energy_steps"] == 0
    assert up["always_seek"]["mean_high_fear_steps"] > 100
    assert up["window_2"]["mean_fear"] < up["window_4"]["mean_fear"] < up["window_8"]["mean_fear"] < up["all_history"]["mean_fear"]
    assert up["window_4"]["mean_fear"] > up["always_seek"]["mean_fear"] + 0.01
    assert up["window_2"]["mean_seeks"] > up["window_4"]["mean_seeks"] > up["window_8"]["mean_seeks"] > up["all_history"]["mean_seeks"]
    print("fresh 100-seed care-window tradeoff/upward-recovery test passed")


def test_care_validation_reproducible():
    a = simulate_care_seeking("trust_window", seed=23, steps=150, trust_window_k=2, p_care=0.15, switch_to=0.85)
    b = simulate_care_seeking("trust_window", seed=23, steps=150, trust_window_k=2, p_care=0.15, switch_to=0.85)
    assert a == b
    print("care validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_care_window_tradeoffs_and_upward_recovery()
    test_care_validation_reproducible()
