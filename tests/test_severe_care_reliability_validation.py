"""Tests for fresh 100-seed care-reliability validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_care_reliability_validation import run_care_reliability_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_care_reliability_fear70_is_only_partial_tail_rescue():
    s = run_care_reliability_validation()["contexts"]
    for modes in s.values():
        for rows in modes.values():
            assert list(rows) == ["0.8", "0.9", "0.95", "1.0"]
            for d in rows.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    f7 = s["f0.70_k30"]
    g = f7["soft_gain3"]
    assert abs(g["0.8"]["mean_high_fear_steps"] - 0.94) < 0.05 and g["0.8"]["high_fear_max"] == 9.0
    assert abs(g["1.0"]["mean_high_fear_steps"] - 0.53) < 0.05
    # 100-seed correction: care1.0 only reduces g3 tail max9->5, not to hard baseline max2
    assert g["0.9"]["high_fear_max"] == 7.0 and g["1.0"]["high_fear_max"] == 5.0
    assert g["1.0"]["high_fear_p90"] == 2.0 and g["1.0"]["high_fear_median"] == 0.0
    assert abs(g["1.0"]["mean_high_fear_steps"] - f7["hard"]["0.8"]["mean_high_fear_steps"]) > 0.2
    assert 0.25 < g["1.0"]["mean_cares"] - g["0.8"]["mean_cares"] < 0.4
    assert abs(g["1.0"]["mean_harms"] - g["0.8"]["mean_harms"]) < 0.03
    assert abs(g["1.0"]["mean_rests"] - g["0.8"]["mean_rests"]) < 1.5
    # hard/g5 at care1 reach zero high-fear tail at F=.70
    assert f7["hard"]["1.0"]["high_fear_max"] == 0 and f7["hard"]["1.0"]["mean_high_fear_steps"] == 0
    assert f7["soft_gain5"]["1.0"]["high_fear_max"] == 0 and f7["soft_gain5"]["1.0"]["mean_high_fear_steps"] == 0
    assert 0.2 < f7["hard"]["1.0"]["mean_cares"] - f7["hard"]["0.8"]["mean_cares"] < 0.4
    assert f7["soft_gain5"]["0.8"]["mean_high_fear_steps"] < g["1.0"]["mean_high_fear_steps"]
    print("fresh 100-seed care-reliability F.70 partial-rescue test passed")


def test_fresh_100_seed_care_reliability_extreme_and_deep_fatigue_limits():
    s = run_care_reliability_validation()["contexts"]
    # F=.90: g5 care1 lowers mean and p90 but max stays8 (100-seed correction; 40-seed max4 not replicated)
    f9 = s["f0.90_k30"]
    assert f9["soft_gain5"]["0.8"]["high_fear_max"] == 8.0 and f9["soft_gain5"]["1.0"]["high_fear_max"] == 8.0
    assert f9["soft_gain5"]["0.8"]["high_fear_p90"] == 8.0 and f9["soft_gain5"]["1.0"]["high_fear_p90"] == 4.0
    assert f9["soft_gain5"]["0.8"]["mean_high_fear_steps"] > 4.0 and abs(f9["soft_gain5"]["1.0"]["mean_high_fear_steps"] - 2.67) < 0.05
    assert 0.3 < f9["soft_gain5"]["1.0"]["mean_cares"] - f9["soft_gain5"]["0.8"]["mean_cares"] < 0.55
    # g3 care1 at F.90 keeps p908/max8
    assert f9["soft_gain3"]["1.0"]["high_fear_max"] == 8.0 and f9["soft_gain3"]["1.0"]["high_fear_p90"] == 8.0
    assert f9["soft_gain3"]["1.0"]["mean_high_fear_steps"] > 3.8
    # hard care1 F=.90 cuts mean2.94->2 and max6->2, at cares+.4/harms+.18
    assert f9["hard"]["0.8"]["high_fear_max"] == 6.0 and f9["hard"]["1.0"]["high_fear_max"] == 2.0
    assert abs(f9["hard"]["1.0"]["mean_high_fear_steps"] - 2.0) < 0.05
    assert 0.3 < f9["hard"]["1.0"]["mean_cares"] - f9["hard"]["0.8"]["mean_cares"] < 0.5
    # deep fatigue: care>=.9 cuts g3/g5 max8->5 once, then no further; hard care1 cuts max5->2
    e = s["e0.15_f0.70_k30"]
    for nm in ("soft_gain3", "soft_gain5"):
        assert e[nm]["0.8"]["high_fear_max"] == 8.0
        for care in ("0.9", "0.95", "1.0"):
            assert e[nm][care]["high_fear_max"] == 5.0
        assert e[nm]["1.0"]["mean_high_fear_steps"] > e[nm]["0.8"]["mean_high_fear_steps"] - 0.6
        assert e[nm]["1.0"]["mean_cares"] > e[nm]["0.8"]["mean_cares"] + 0.2
    assert e["hard"]["0.8"]["high_fear_max"] == 5.0 and e["hard"]["1.0"]["high_fear_max"] == 2.0
    assert abs(e["hard"]["1.0"]["mean_high_fear_steps"] - 2.0) < 0.05
    print("fresh 100-seed care-reliability extreme/deep-fatigue test passed")


def test_care_reliability_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45, initial_care_available=1.0,
              care_mode="severe_graded_soft", severe_soft_gain=5.0,
              post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("care-reliability validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_care_reliability_fear70_is_only_partial_tail_rescue()
    test_fresh_100_seed_care_reliability_extreme_and_deep_fatigue_limits()
    test_care_reliability_validation_reproducible()
