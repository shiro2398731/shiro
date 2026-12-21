"""Tests for fresh 100-seed growing-caution decay validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_growing_validation import run_growing_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_growing_A_is_protective_balance_not_dominant():
    c = run_growing_validation()["cases"]
    for case in c.values():
        for d in case.values():
            assert d["total_crashes"] == 0
    # stable low: more protective than fixed-.003 recovery but recovers less novelty/caution
    low = c["stable_low"]
    f, a, r, g = (low[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > a["mean_novelty_total"]
    assert g["mean_novelty_total"] < r["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    assert r["mean_caution"] < g["mean_caution"] < a["mean_caution"]
    # stable mid: novelty slightly below fixed-.003/no-decay but protection better than fixed-.003
    mid = c["stable_mid"]
    f, a, r, g = (mid[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"]
    assert g["mean_novelty_total"] < r["mean_novelty_total"] and g["mean_novelty_total"] < a["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"] and g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    # stable high: beats fixed-.003 on fear/harms/unmet and novelty, small cost vs no-decay
    high = c["stable_high"]
    f, a, r, g = (high[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"] and g["mean_novelty_total"] > r["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"] and g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    assert g["mean_unmet_integral"] < r["mean_unmet_integral"] and g["mean_unmet_integral"] > a["mean_unmet_integral"]
    # high -> low: better protection than fixed-.003 but less recovery novelty/caution
    hl = c["high_to_low"]
    f, a, r, g = (hl[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"] and g["mean_novelty_total"] > a["mean_novelty_total"]
    assert g["mean_novelty_total"] < r["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"] and g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    assert g["mean_late_novelty_total"] > a["mean_late_novelty_total"]
    assert g["mean_late_novelty_total"] < r["mean_late_novelty_total"]
    assert g["mean_late_harms"] < f["mean_late_harms"] and g["mean_late_harms"] < r["mean_late_harms"] and g["mean_late_harms"] > a["mean_late_harms"]
    assert r["mean_caution"] < g["mean_caution"] < a["mean_caution"]
    # low -> high: best novelty and better than fixed-.003 on harms/fear, still small cost vs no-decay
    lh = c["low_to_high"]
    f, a, r, g = (lh[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"] and g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    assert g["mean_late_harms"] < f["mean_late_harms"] and g["mean_late_harms"] < r["mean_late_harms"] and g["mean_late_harms"] > a["mean_late_harms"]
    assert g["mean_late_novelty_total"] > r["mean_late_novelty_total"] and g["mean_late_novelty_total"] < a["mean_late_novelty_total"]
    assert g["mean_caution"] > 0.3 and g["mean_late_high_fear_steps"] < 1
    print("fresh 100-seed growing-A protective balance test passed")


def test_growing_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_recover_growing", seed=91, steps=150,
                                     p_harm=0.70, p_harm_after=0.20)
    b = simulate_safety_exploration("adaptive_gate_recover_growing", seed=91, steps=150,
                                     p_harm=0.70, p_harm_after=0.20)
    assert a == b
    print("growing validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_growing_A_is_protective_balance_not_dominant()
    test_growing_validation_reproducible()
