"""Tests for fresh 100-seed validation of safe-period caution recovery (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_caution_recovery_validation import run_caution_recovery_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_caution_recovery_steady_and_switch_directions():
    h = run_caution_recovery_validation()
    c = h["cases"]
    for case in c.values():
        for d in case.values():
            assert d["total_crashes"] == 0
    for k, d in h["fast_decay_01"].items():
        assert d["total_crashes"] == 0
    # stable low: recovers caution/novelty, keeps strong protection vs fixed
    low = c["stable_low"]
    f, a, r = low["integrated"], low["adaptive_gate"], low["adaptive_recover"]
    assert r["mean_caution"] < a["mean_caution"] / 2
    assert r["mean_novelty_total"] > a["mean_novelty_total"]
    assert r["mean_novelty_total"] <= f["mean_novelty_total"] + 0.05
    assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    assert r["mean_harms"] < f["mean_harms"] and r["mean_harms"] > a["mean_harms"]
    assert r["mean_unmet_integral"] < f["mean_unmet_integral"] / 5
    # stable mid/high: still strongly protective, slightly less cautious than adaptive
    for case_name in ("stable_mid", "stable_high"):
        row = c[case_name]
        f, a, r = row["integrated"], row["adaptive_gate"], row["adaptive_recover"]
        assert r["mean_caution"] < a["mean_caution"]
        assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
        assert r["mean_high_fear_steps"] < 2.0
        assert r["mean_harms"] < f["mean_harms"] and r["mean_harms"] > a["mean_harms"]
        assert r["mean_novelty_total"] > f["mean_novelty_total"]
    # high -> low: recovers late novelty near fixed and lowers final caution,
    # while retaining protection vs fixed
    hl = c["high_to_low"]
    f, a, r = hl["integrated"], hl["adaptive_gate"], hl["adaptive_recover"]
    assert r["mean_late_novelty_total"] > a["mean_late_novelty_total"]
    assert r["mean_late_novelty_total"] >= f["mean_late_novelty_total"] - 0.05
    assert r["mean_caution"] < a["mean_caution"] / 1.5 and r["mean_caution"] > 0.05
    assert r["mean_late_high_fear_steps"] < 1
    assert r["mean_late_harms"] < f["mean_late_harms"]
    assert r["mean_late_risky_explores"] > a["mean_late_risky_explores"]
    assert r["mean_novelty_total"] > a["mean_novelty_total"]
    # low -> high: protects quickly, novelty >= fixed, small protection cost vs adaptive
    lh = c["low_to_high"]
    f, a, r = lh["integrated"], lh["adaptive_gate"], lh["adaptive_recover"]
    assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert r["mean_late_high_fear_steps"] < 1
    assert r["mean_late_harms"] < f["mean_late_harms"]
    assert r["mean_caution"] > 0.3
    assert r["mean_novelty_total"] > f["mean_novelty_total"]
    assert r["mean_harms"] > a["mean_harms"]
    assert r["mean_late_novelty_total"] < a["mean_late_novelty_total"]
    # fast decay .01 loses protection: stable high and high->low high-fear steps high
    assert h["fast_decay_01"]["stable_high"]["mean_high_fear_steps"] > 20
    assert h["fast_decay_01"]["stable_high"]["mean_caution"] < 0.2
    assert h["fast_decay_01"]["high_to_low"]["mean_high_fear_steps"] > 10
    assert h["fast_decay_01"]["high_to_low"]["mean_caution"] < 0.1
    assert c["high_to_low"]["adaptive_recover"]["mean_high_fear_steps"] < 2
    print("fresh 100-seed caution recovery validation test passed")


def test_caution_recovery_reproducible():
    a = simulate_safety_exploration("adaptive_gate_recover", seed=73, steps=150,
                                     p_harm=0.70, p_harm_after=0.20, caution_safe_decay=0.003)
    b = simulate_safety_exploration("adaptive_gate_recover", seed=73, steps=150,
                                     p_harm=0.70, p_harm_after=0.20, caution_safe_decay=0.003)
    assert a == b
    print("caution recovery reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_caution_recovery_steady_and_switch_directions()
    test_caution_recovery_reproducible()
