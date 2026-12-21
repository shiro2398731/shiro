"""Test random-switch long-horizon relief-efficiency policies (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_random_switch import run_random_switch  # noqa: E402
from src.L5_cognition.relief_efficiency_research import simulate_random_switch  # noqa: E402


def test_random_switch_long_horizon_ordering_and_tradeoffs():
    h = run_random_switch()
    learn = h["learn"]
    window = h["learn_window"]
    stale = h["learn_window_stale"]
    # stale bonus gives lowest wrong-choice share in non-stationary random switching
    assert stale["mean_mismatch_rate"] < window["mean_mismatch_rate"] < learn["mean_mismatch_rate"]
    assert stale["mean_mismatch_rate"] < 0.4
    assert stale["mean_tension"] < learn["mean_tension"]
    # all policies survive in this benign toy long run
    for d in (learn, window, stale):
        assert d["total_crashes"] == 0
        assert d["mean_low_energy_steps"] == 0
        assert d["mean_high_tension_steps"] == 0
        assert d["mean_unmet_integral"] == 0
        assert d["mean_energy"] >= 0.95
    # cost of stale probing: more relief attempts after burn and slightly lower energy
    assert stale["mean_reliefs_after_burn"] > learn["mean_reliefs_after_burn"]
    assert stale["mean_energy"] <= window["mean_energy"] + 0.01
    # deterministic for fixed seed
    a = simulate_random_switch("learn_window_stale", seed=3, steps=600, explore_prob=0.12, window_k=3, staleness_weight=0.15)
    b = simulate_random_switch("learn_window_stale", seed=3, steps=600, explore_prob=0.12, window_k=3, staleness_weight=0.15)
    assert a[1] == b[1] and a[0].relief_log == b[0].relief_log
    print("random-switch long-horizon test passed")


if __name__ == "__main__":
    test_random_switch_long_horizon_ordering_and_tradeoffs()
