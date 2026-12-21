"""Tests for fresh 100-seed high-gain x reliability validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_high_gain_reliability_validation import run_high_gain_reliability_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_g8_care1_matches_hard_care1_at_fear90_with_fewer_cares():
    s = run_high_gain_reliability_validation()["contexts"]
    for modes in s.values():
        for d in modes.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    f9 = s["f0.90_k30"]
    h1, g8 = f9["hard_c1.0"], f9["g8_c1.0"]
    assert abs(h1["mean_high_fear_steps"] - 2.0) < 0.05 and h1["high_fear_max"] == 2.0
    assert abs(g8["mean_high_fear_steps"] - 2.0) < 0.05 and g8["high_fear_max"] == 2.0
    assert g8["high_fear_median"] == 2.0 and g8["high_fear_p90"] == 2.0
    assert abs(g8["mean_harms"] - h1["mean_harms"]) < 0.03 and abs(g8["mean_unmet"] - h1["mean_unmet"]) < 0.01
    assert g8["mean_cares"] < h1["mean_cares"] - 0.45 and g8["mean_rests"] < h1["mean_rests"] - 2.5
    assert g8["mean_novelty"] >= h1["mean_novelty"] - 0.02
    assert abs(g8["mean_explores"] - h1["mean_explores"]) < 0.05
    # both knobs needed: g8 care.8/.9 leave max7/max6; g5 care1 leaves max8
    assert f9["g8_c0.8"]["high_fear_max"] == 7.0 and f9["g8_c0.9"]["high_fear_max"] == 6.0
    assert f9["g5_c1.0"]["high_fear_max"] == 8.0 and abs(f9["g5_c1.0"]["mean_high_fear_steps"] - 2.67) < 0.05
    # g12/g20 care1 also match tail but cost more cares than g8
    for nm in ("g12_c1.0", "g20_c1.0"):
        assert abs(f9[nm]["mean_high_fear_steps"] - 2.0) < 0.05 and f9[nm]["high_fear_max"] == 2.0
        assert f9[nm]["mean_cares"] > g8["mean_cares"]
    assert f9["g8_c1.0"]["mean_cares"] < f9["g12_c1.0"]["mean_cares"] < f9["g20_c1.0"]["mean_cares"] < h1["mean_cares"]
    print("fresh 100-seed g8+care1 F.90 test passed")


def test_fresh_100_seed_deep_fatigue_needs_g12_care1_and_f70_g5_care1_cheapest_zero_tail():
    s = run_high_gain_reliability_validation()["contexts"]
    e = s["e0.15_f0.70_k30"]
    h1, g12 = e["hard_c1.0"], e["g12_c1.0"]
    assert abs(h1["mean_high_fear_steps"] - 2.0) < 0.05 and h1["high_fear_max"] == 2.0
    assert abs(e["g8_c1.0"]["mean_high_fear_steps"] - 2.44) < 0.05 and e["g8_c1.0"]["high_fear_max"] == 5.0
    for nm in ("g12_c0.8", "g12_c0.9", "g20_c0.8"):
        assert e[nm]["high_fear_max"] == 5.0
    assert abs(g12["mean_high_fear_steps"] - 2.0) < 0.05 and g12["high_fear_max"] == 2.0
    assert g12["high_fear_median"] == 2.0 and g12["high_fear_p90"] == 2.0
    assert abs(g12["mean_harms"] - h1["mean_harms"]) < 0.04 and abs(g12["mean_unmet"] - h1["mean_unmet"]) < 0.01
    assert g12["mean_cares"] < h1["mean_cares"] - 0.25 and g12["mean_rests"] < h1["mean_rests"] - 1.5
    assert abs(g12["mean_novelty"] - h1["mean_novelty"]) < 0.02
    assert abs(e["g20_c1.0"]["mean_high_fear_steps"] - 2.0) < 0.05 and e["g20_c1.0"]["high_fear_max"] == 2.0
    assert e["g20_c1.0"]["mean_cares"] > g12["mean_cares"]
    f7 = s["f0.70_k30"]
    for nm in ("g5_c1.0", "g8_c1.0", "g12_c1.0", "g20_c1.0"):
        assert f7[nm]["mean_high_fear_steps"] == 0 and f7[nm]["high_fear_max"] == 0
        assert abs(f7[nm]["mean_harms"] - 9.50) < 0.05 and f7[nm]["mean_unmet"] == 0
    assert f7["g5_c1.0"]["mean_cares"] < f7["g8_c1.0"]["mean_cares"] < f7["g12_c1.0"]["mean_cares"] < f7["g20_c1.0"]["mean_cares"]
    assert f7["g5_c1.0"]["mean_rests"] < f7["g8_c1.0"]["mean_rests"] < f7["g12_c1.0"]["mean_rests"]
    assert f7["g5_c1.0"]["mean_cares"] < f7["hard_c1.0"]["mean_cares"] - 0.7
    assert f7["g5_c1.0"]["mean_rests"] < f7["hard_c1.0"]["mean_rests"] - 3.0
    # fresh100: g5 care.8 already leaves max2 (not max1); care1 removes it at small cost
    assert f7["g5_c0.8"]["high_fear_max"] == 2.0 and f7["g5_c0.8"]["mean_high_fear_steps"] > 0.2
    assert f7["g5_c1.0"]["mean_cares"] > f7["g5_c0.8"]["mean_cares"] + 0.15
    print("fresh 100-seed deep-fatigue/F.70 tier test passed")


def test_high_gain_reliability_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.90, p_harm=0.45, initial_care_available=1.0,
              care_mode="severe_graded_soft", severe_soft_gain=8.0,
              post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("high-gain x reliability validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_g8_care1_matches_hard_care1_at_fear90_with_fewer_cares()
    test_fresh_100_seed_deep_fatigue_needs_g12_care1_and_f70_g5_care1_cheapest_zero_tail()
    test_high_gain_reliability_validation_reproducible()
