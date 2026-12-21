"""Tests for fresh 100-seed soft-gain escalation validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_soft_gain_escalation_validation import run_soft_gain_escalation_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_gain5_closes_g3_tail_at_fear70_k30_and_k60():
    s = run_soft_gain_escalation_validation()["contexts"]
    for modes in s.values():
        for d in modes.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    f7 = s["f0.7_k30"]
    assert abs(f7["soft_gain3"]["mean_high_fear_steps"] - 0.94) < 0.05
    assert f7["soft_gain3"]["high_fear_max"] == 9.0 and f7["soft_gain3"]["high_fear_p90"] == 3.0
    for name in ("soft_gain5", "soft_gain8"):
        assert abs(f7[name]["mean_high_fear_steps"] - f7["hard"]["mean_high_fear_steps"]) < 0.03
        assert f7[name]["high_fear_max"] == f7["hard"]["high_fear_max"] == 2.0
        assert f7[name]["high_fear_p90"] == 1.0 and f7[name]["high_fear_median"] == 0.0
        assert abs(f7[name]["mean_harms"] - f7["soft_gain3"]["mean_harms"]) < 0.03
        assert abs(f7[name]["mean_novelty"] - f7["soft_gain3"]["mean_novelty"]) < 0.03
    assert 0.4 < f7["soft_gain5"]["mean_cares"] - f7["soft_gain3"]["mean_cares"] < 0.7
    assert 1.5 < f7["soft_gain5"]["mean_rests"] - f7["soft_gain3"]["mean_rests"] < 3.0
    assert abs(f7["soft_gain5"]["mean_explores"] - f7["soft_gain3"]["mean_explores"]) < 0.05
    f7k = s["f0.7_k60"]
    assert f7k["soft_gain3"]["high_fear_max"] == 9.0 and f7k["soft_gain3"]["high_fear_p90"] == 3.0
    assert f7k["soft_gain5"]["high_fear_max"] == 2.0 and f7k["soft_gain5"]["high_fear_p90"] == 1.0
    assert abs(f7k["soft_gain5"]["mean_high_fear_steps"] - f7k["hard"]["mean_high_fear_steps"]) < 0.03
    for key in ("mean_harms", "mean_novelty", "mean_cares", "mean_rests", "mean_explores", "mean_safe_probes"):
        assert abs(f7k["soft_gain5"][key] - f7k["soft_gain3"][key]) < 0.3
    assert abs(f7k["soft_gain5"]["mean_cares"] - f7k["soft_gain3"]["mean_cares"]) < 0.05
    assert abs(f7k["soft_gain5"]["mean_rests"] - f7k["soft_gain3"]["mean_rests"]) < 0.6
    print("fresh 100-seed gain5 F.70 tail-closure test passed")


def test_fresh_100_seed_gain5_not_universal_extreme_contexts_and_low_fear_cost():
    s = run_soft_gain_escalation_validation()["contexts"]
    # extreme F=.90: mean improves with g5 but max stays 8 (hard max6); g8 mean~hard but max7>hard6
    for ctx in ("f0.9_k30", "f0.9_k60"):
        r = s[ctx]
        assert abs(r["hard"]["high_fear_max"] - 6.0) < 0.05 and r["hard"]["mean_high_fear_steps"] < 3.05
        assert r["soft_gain3"]["high_fear_max"] == 8.0 and r["soft_gain3"]["high_fear_p90"] == 8.0
        assert r["soft_gain5"]["mean_high_fear_steps"] < r["soft_gain3"]["mean_high_fear_steps"] - 0.7
        assert r["soft_gain5"]["high_fear_max"] == 8.0
        assert abs(r["soft_gain8"]["mean_high_fear_steps"] - r["hard"]["mean_high_fear_steps"]) < 0.15
        assert r["soft_gain8"]["high_fear_max"] == 7.0
        assert r["soft_gain5"]["mean_cares"] > r["soft_gain3"]["mean_cares"] + 0.1
    # deep fatigue: g5 mean helps a little, max8 stays; g8 matches hard max5 but mean still slightly above hard
    e15 = s["e0.15_f0.7_k30"]
    assert abs(e15["hard"]["high_fear_max"] - 5.0) < 0.05 and e15["hard"]["mean_high_fear_steps"] < 2.6
    assert e15["soft_gain3"]["high_fear_max"] == 8.0 and e15["soft_gain5"]["high_fear_max"] == 8.0
    assert e15["soft_gain5"]["mean_high_fear_steps"] < e15["soft_gain3"]["mean_high_fear_steps"] - 0.25
    assert e15["soft_gain8"]["high_fear_max"] == 5.0 and e15["soft_gain8"]["mean_high_fear_steps"] > e15["hard"]["mean_high_fear_steps"] + 0.2
    assert e15["soft_gain5"]["mean_harms"] < e15["soft_gain3"]["mean_harms"] and e15["soft_gain8"]["mean_harms"] < e15["soft_gain5"]["mean_harms"]
    # low fear: g3->g5 pays more cares/rests with no high-fear gain; k60 mostly free
    for ctx in ("f0.1_k30", "f0.5_k30"):
        r = s[ctx]
        assert abs(r["soft_gain5"]["mean_high_fear_steps"] - r["soft_gain3"]["mean_high_fear_steps"]) < 0.02
        assert r["soft_gain5"]["high_fear_max"] == r["soft_gain3"]["high_fear_max"]
        assert r["soft_gain5"]["mean_cares"] > r["soft_gain3"]["mean_cares"] + 0.4
        assert r["soft_gain5"]["mean_rests"] > r["soft_gain3"]["mean_rests"] + 1.5
        assert abs(r["soft_gain5"]["mean_harms"] - r["soft_gain3"]["mean_harms"]) < 0.05
    f5k = s["f0.5_k60"]
    assert abs(f5k["soft_gain5"]["mean_high_fear_steps"] - f5k["soft_gain3"]["mean_high_fear_steps"]) < 0.02
    assert abs(f5k["soft_gain5"]["mean_cares"] - f5k["soft_gain3"]["mean_cares"]) < 0.1
    assert abs(f5k["soft_gain5"]["mean_rests"] - f5k["soft_gain3"]["mean_rests"]) < 0.5
    assert abs(f5k["soft_gain5"]["mean_harms"] - f5k["soft_gain3"]["mean_harms"]) < 0.03
    print("fresh 100-seed gain5 extreme-context/low-fear test passed")


def test_soft_gain_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45, initial_care_available=0.80,
              care_mode="severe_graded_soft", severe_soft_gain=5.0,
              post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("soft-gain validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_gain5_closes_g3_tail_at_fear70_k30_and_k60()
    test_fresh_100_seed_gain5_not_universal_extreme_contexts_and_low_fear_cost()
    test_soft_gain_validation_reproducible()
