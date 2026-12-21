"""Tests for fresh 100-seed urgency-escalation validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_urgency_escalation_validation import run_urgency_escalation_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_escalation_fear70_cheap_partial_tail_cleanup_and_saturation():
    s = run_urgency_escalation_validation()["contexts"]
    for modes in s.values():
        for rows in modes.values():
            assert list(rows) == ["0.0", "0.25", "0.5", "1.0", "2.0"]
            for d in rows.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    f7 = s["f0.70_k30"]["g3_c0.8"]
    assert abs(f7["0.0"]["mean_high_fear_steps"] - 0.94) < 0.05 and f7["0.0"]["high_fear_max"] == 9.0
    assert abs(f7["0.25"]["mean_high_fear_steps"] - 0.68) < 0.05 and f7["0.25"]["high_fear_max"] == 5.0
    assert abs(f7["0.5"]["mean_high_fear_steps"] - 0.55) < 0.05 and f7["0.5"]["high_fear_max"] == 2.0
    assert f7["0.5"]["high_fear_p90"] == 2.0
    assert f7["1.0"]["mean_high_fear_steps"] == f7["2.0"]["mean_high_fear_steps"] == f7["0.5"]["mean_high_fear_steps"]
    assert f7["0.5"]["high_fear_max"] == 2.0 and f7["2.0"]["high_fear_max"] == 2.0
    assert 0.12 < f7["0.5"]["mean_cares"] - f7["0.0"]["mean_cares"] < 0.22
    assert 0.7 < f7["0.5"]["mean_rests"] - f7["0.0"]["mean_rests"] < 1.4
    # after saturation more escalation only costs cares
    assert f7["0.5"]["mean_cares"] < f7["1.0"]["mean_cares"] < f7["2.0"]["mean_cares"]
    assert abs(f7["0.5"]["mean_harms"] - 9.45) < 0.05 and f7["0.5"]["mean_novelty"] > 16.7
    # g3 care1.0 esc.5 reaches max1/.30 at cares4.24, cheaper than g5 care.8 cares4.34 with better tail
    g1 = s["f0.70_k30"]["g3_c1.0"]
    assert g1["0.0"]["high_fear_max"] == 5.0
    assert abs(g1["0.5"]["mean_high_fear_steps"] - 0.30) < 0.04 and g1["0.5"]["high_fear_max"] == 1.0
    assert abs(g1["0.5"]["mean_cares"] - 4.24) < 0.05
    assert g1["0.5"]["mean_cares"] < s["f0.70_k30"]["g5_c0.8"]["0.0"]["mean_cares"]
    assert g1["0.5"]["mean_high_fear_steps"] > s["f0.70_k30"]["g5_c1.0"]["0.0"]["mean_high_fear_steps"] - 0.02
    # for g5 care.8 at F=.70 escalation does not change residual high-fear .29/max2, only adds care cost
    g5 = s["f0.70_k30"]["g5_c0.8"]
    for esc in ("0.25", "0.5", "1.0", "2.0"):
        assert g5[esc]["high_fear_max"] == g5["0.0"]["high_fear_max"] == 2.0
        assert abs(g5[esc]["mean_high_fear_steps"] - 0.29) < 0.03
        assert g5[esc]["mean_cares"] > g5["0.0"]["mean_cares"]
    print("fresh 100-seed escalation F.70 test passed")


def test_fresh_100_seed_escalation_deep_fatigue_matches_hard_care1_tail_with_fewer_cares_rests():
    s = run_urgency_escalation_validation()["contexts"]
    # references from the fresh100 high-gain x reliability validation
    hard_c1_hf, hard_c1_max, hard_c1_cares, hard_c1_rests = 2.0, 2.0, 5.48, 245.4
    e = s["e0.15_f0.70_k30"]["g3_c1.0"]
    assert abs(e["0.0"]["mean_high_fear_steps"] - 3.53) < 0.05 and e["0.0"]["high_fear_max"] == 5.0
    assert abs(e["2.0"]["mean_high_fear_steps"] - hard_c1_hf) < 0.05 and e["2.0"]["high_fear_max"] == hard_c1_max
    assert e["2.0"]["high_fear_median"] == 2.0 and e["2.0"]["high_fear_p90"] == 2.0
    assert e["2.0"]["mean_cares"] < hard_c1_cares - 0.9 and e["2.0"]["mean_rests"] < hard_c1_rests - 3.5
    assert abs(e["2.0"]["mean_harms"] - 9.45) < 0.05 and abs(e["2.0"]["mean_unmet"] - 0.11) < 0.005
    # cheaper than static g12+care1.0 (cares5.15, rests243.2)
    assert e["2.0"]["mean_cares"] < 5.15 and e["2.0"]["mean_rests"] < 243.2
    # g3 care.8 esc2 matches static g8+care1.0 mean2.44/max5 at fewer cares/rests and lower harms
    g8 = s["e0.15_f0.70_k30"]["g3_c0.8"]
    assert abs(g8["2.0"]["mean_high_fear_steps"] - 2.44) < 0.05 and g8["2.0"]["high_fear_max"] == 5.0
    assert g8["2.0"]["mean_cares"] < 5.04 - 0.5 and g8["2.0"]["mean_rests"] < 240.0
    assert g8["2.0"]["mean_harms"] < 9.59
    # g5 care1.0 esc.5 already reaches mean2/max2 at cares4.64, rests241.3, harms9.48
    g5 = s["e0.15_f0.70_k30"]["g5_c1.0"]
    assert abs(g5["0.5"]["mean_high_fear_steps"] - 2.0) < 0.05 and g5["0.5"]["high_fear_max"] == 2.0
    assert abs(g5["0.5"]["mean_cares"] - 4.64) < 0.05
    print("fresh 100-seed escalation deep-fatigue test passed")


def test_fresh_100_seed_escalation_fear90_partial_and_low_or_moderate_fear_small_premium():
    s = run_urgency_escalation_validation()["contexts"]
    f9 = s["f0.90_k30"]["g3_c1.0"]
    assert f9["0.0"]["high_fear_max"] == 8.0 and f9["0.5"]["high_fear_max"] == 8.0
    assert f9["1.0"]["high_fear_max"] == 5.0 and f9["2.0"]["high_fear_max"] == 3.0
    assert abs(f9["2.0"]["mean_high_fear_steps"] - 2.65) < 0.05 and f9["2.0"]["mean_high_fear_steps"] > 2.3
    assert f9["2.0"]["mean_cares"] < 6.5  # cheaper than g8 care1.0 6.89, but tail max3 vs2
    g5 = s["f0.90_k30"]["g5_c1.0"]
    assert g5["0.0"]["high_fear_max"] == 8.0 and g5["0.5"]["high_fear_max"] == 4.0
    assert g5["1.0"]["high_fear_max"] == 3.0 and g5["2.0"]["high_fear_max"] == 3.0
    assert abs(g5["1.0"]["mean_high_fear_steps"] - 2.34) < 0.05
    assert g5["1.0"]["mean_high_fear_steps"] > 2.3
    assert g5["1.0"]["mean_cares"] < 6.89 - 0.2
    # g3 care.8 at F=.90 even esc2 leaves max7/mean3.48
    g8 = s["f0.90_k30"]["g3_c0.8"]
    assert g8["2.0"]["high_fear_max"] == 7.0 and g8["2.0"]["mean_high_fear_steps"] > 3.2
    # F=.10 no high-fear gain, small care/rest premium
    f10 = s["f0.10_k30"]["g3_c0.8"]
    assert f10["0.25"]["mean_high_fear_steps"] == 0 and f10["0.0"]["mean_high_fear_steps"] == 0
    assert abs(f10["0.25"]["mean_harms"] - 10.36) < 0.05
    assert 0.04 < f10["0.25"]["mean_cares"] - f10["0.0"]["mean_cares"] < 0.1
    assert 0.4 < f10["0.25"]["mean_rests"] - f10["0.0"]["mean_rests"] < 1.0
    # F=.50 high-fear .61/max2 unchanged, esc premium
    f50 = s["f0.50_k30"]["g3_c0.8"]
    assert f50["0.25"]["high_fear_max"] == 2.0 and abs(f50["0.25"]["mean_high_fear_steps"] - 0.61) < 0.03
    assert 0.1 < f50["0.25"]["mean_cares"] - f50["0.0"]["mean_cares"] < 0.25
    assert 0.5 < f50["0.25"]["mean_rests"] - f50["0.0"]["mean_rests"] < 1.2
    print("fresh 100-seed escalation F.90/low-fear test passed")


def test_urgency_validation_reproducible():
    kw = dict(seed=1007, steps=200, initial_fear=0.70, initial_energy=0.15, p_harm=0.45,
              initial_care_available=1.0, care_mode="severe_graded_soft", severe_soft_gain=3.0,
              severe_soft_escalation=2.0, post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("urgency escalation validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_escalation_fear70_cheap_partial_tail_cleanup_and_saturation()
    test_fresh_100_seed_escalation_deep_fatigue_matches_hard_care1_tail_with_fewer_cares_rests()
    test_fresh_100_seed_escalation_fear90_partial_and_low_or_moderate_fear_small_premium()
    test_urgency_validation_reproducible()
