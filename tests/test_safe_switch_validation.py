"""Tests for fresh 100-seed safe-value reversal/lock-in validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_safe_switch_validation import run_safe_switch_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_low_to_high_lockin_mix_recovery():
    c = run_safe_switch_validation()["cases"]
    for case in c.values():
        for d in case.values():
            assert d["total_crashes"] == 0
    lh = c["low_to_high"]
    f, r, v, mx = (lh[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    # full-rest value_aware locks out permanently at low phase
    assert v["mean_late_safe_explores"] == 0
    assert abs(v["mean_late_novelty_total"] - c["stable_low"]["adaptive_value_aware"]["mean_late_novelty_total"]) < 1e-9
    assert v["mean_late_novelty_total"] < r["mean_late_novelty_total"] / 2
    assert v["mean_unmet_integral"] > 20 and v["mean_harms"] > f["mean_harms"]
    # mix re-probes and recovers; whole/late novelty above recover/fixed, unmet near recover
    assert mx["mean_late_novelty_total"] > 2 * v["mean_late_novelty_total"]
    assert mx["mean_late_novelty_total"] > r["mean_late_novelty_total"]
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] > f["mean_novelty_total"]
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.2
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < v["mean_harms"]
    assert mx["mean_high_fear_steps"] < 1 and mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert mx["mean_late_harms"] > r["mean_late_harms"] and mx["mean_late_harms"] < v["mean_late_harms"]
    print("fresh 100-seed low-to-high lock-in/mix recovery test passed")


def test_fresh_100_seed_high_to_low_mix_roughly_matches_recover_not_better():
    c = run_safe_switch_validation()["cases"]
    hl = c["high_to_low"]
    f, r, v, mx = (hl[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    for d in (f, r, v, mx):
        assert d["total_crashes"] == 0
    # 40-seed "mix slightly better in high->low" does NOT replicate as a win; it roughly matches recover
    assert mx["mean_novelty_total"] < r["mean_novelty_total"]
    assert r["mean_novelty_total"] - mx["mean_novelty_total"] < 0.2
    assert mx["mean_late_novelty_total"] < r["mean_late_novelty_total"]
    assert r["mean_late_novelty_total"] - mx["mean_late_novelty_total"] < 0.1
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < r["mean_harms"] + 1
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.2
    assert mx["mean_high_fear_steps"] < 1
    assert mx["mean_late_harms"] > r["mean_late_harms"]
    assert mx["mean_late_harms"] < f["mean_late_harms"]
    # full-rest value_aware has higher novelty but at clear protection/unmet cost
    assert v["mean_novelty_total"] > r["mean_novelty_total"]
    assert v["mean_harms"] > r["mean_harms"] and v["mean_late_harms"] > mx["mean_late_harms"]
    assert v["mean_unmet_integral"] > 10 * r["mean_unmet_integral"]
    # stable high: value-aware and mix equal recover
    sh = c["stable_high"]
    for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms", "mean_unmet_integral", "mean_risky_explores", "mean_safe_explores"):
        assert abs(sh["adaptive_value_mix"][metric] - sh["adaptive_recover"][metric]) < 1e-9, metric
    print("fresh 100-seed high-to-low mix-vs-recover limits test passed")


def test_safe_switch_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=101, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=101, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125)
    assert a == b
    print("safe-value switch validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_low_to_high_lockin_mix_recovery()
    test_fresh_100_seed_high_to_low_mix_roughly_matches_recover_not_better()
    test_safe_switch_validation_reproducible()
