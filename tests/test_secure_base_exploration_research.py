"""Tests for isolated secure-base care-seeking x exploration x fatigue toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.secure_base_exploration_research import (  # noqa: E402
    simulate_secure_base, summarize_secure_base,
)


def _all(**kw):
    return {p: summarize_secure_base(p, **kw) for p in ("no_care", "always_seek", "trust_window")}


def test_reliable_care_releases_energy_and_exploration_secure_base_effect():
    r = _all(p_care=0.85)
    no, seek, trust = r["no_care"], r["always_seek"], r["trust_window"]
    assert no["total_crashes"] == 0 and trust["total_crashes"] == 0
    # secure base (toy): trust_window exploration/novelty > no_care, lower energy depletion/fear
    assert trust["mean_novelty_total"] > no["mean_novelty_total"]
    assert trust["mean_explores"] > no["mean_explores"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 5
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"] / 3
    assert trust["mean_unmet_integral"] < no["mean_unmet_integral"] / 5
    assert trust["mean_seeks"] > 10 and trust["mean_care_successes"] > 10
    # always seeking reliable care also frees energy/exploration
    assert seek["mean_novelty_total"] > no["mean_novelty_total"]
    assert seek["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 5
    print("secure-base reliable care test passed")


def test_unreliable_care_collapse_vs_adaptive_tradeoff():
    r = _all(p_care=0.15)
    no, seek, trust = r["no_care"], r["always_seek"], r["trust_window"]
    assert seek["total_crashes"] == 0  # toy benign; collapse is energy/fear/novelty not death
    assert seek["mean_low_energy_steps"] > 50 and seek["mean_high_fear_steps"] > 150
    assert seek["mean_novelty_total"] < no["mean_novelty_total"] - 5
    # trust_window avoids collapse; learns mostly self-soothing
    assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 10
    assert trust["mean_low_energy_steps"] < seek["mean_low_energy_steps"] * 0.75
    assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 5
    assert trust["mean_seeks"] < 10 and trust["mean_self_soothes"] > 40
    # but trust-learning still has a small overhead vs never relying on care
    assert trust["mean_low_energy_steps"] > no["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > no["mean_high_fear_steps"]
    assert trust["mean_novelty_total"] < no["mean_novelty_total"]
    print("secure-base unreliable care tradeoff test passed")


def test_switch_down_and_up_trust_window_vs_always_seek_and_no_care():
    down = _all(p_care=0.85, switch_to=0.15)
    up = _all(p_care=0.15, switch_to=0.85)
    for case in (down, up):
        no, seek, trust = case["no_care"], case["always_seek"], case["trust_window"]
        assert seek["mean_high_fear_steps"] > 80 and seek["mean_low_energy_steps"] > 20
        assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 8
        assert trust["mean_low_energy_steps"] < seek["mean_low_energy_steps"] * 1.3
        assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 3
        assert trust["mean_high_fear_steps"] < 20
    # down: early reliable care advantage survives after shift -> trust beats no_care
    assert down["trust_window"]["mean_low_energy_steps"] < down["no_care"]["mean_low_energy_steps"]
    assert down["trust_window"]["mean_high_fear_steps"] < down["no_care"]["mean_high_fear_steps"]
    assert down["trust_window"]["mean_novelty_total"] > down["no_care"]["mean_novelty_total"]
    # up: lingering early unreliable cost + not fully re-discovering care -> trust slightly behind no_care
    assert up["trust_window"]["mean_low_energy_steps"] > up["no_care"]["mean_low_energy_steps"]
    assert up["trust_window"]["mean_high_fear_steps"] > up["no_care"]["mean_high_fear_steps"]
    assert up["trust_window"]["mean_novelty_total"] < up["no_care"]["mean_novelty_total"]
    # reproducibility
    a = simulate_secure_base("trust_window", seed=17, steps=120, p_care=0.15, switch_to=0.85)
    b = simulate_secure_base("trust_window", seed=17, steps=120, p_care=0.15, switch_to=0.85)
    assert a == b
    print("secure-base switch/limits test passed")


if __name__ == "__main__":
    test_reliable_care_releases_energy_and_exploration_secure_base_effect()
    test_unreliable_care_collapse_vs_adaptive_tradeoff()
    test_switch_down_and_up_trust_window_vs_always_seek_and_no_care()
