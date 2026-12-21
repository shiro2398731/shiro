"""Tests for fresh 100-seed danger robustness validation of value-aware policies (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_danger_robustness_validation import run_danger_robustness_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_mix_matches_recover_with_small_tradeoffs_at_both_danger_ends():
    c = run_danger_robustness_validation()["danger_levels"]
    for row in c.values():
        for d in row.values():
            assert d["total_crashes"] == 0
    low = c["0.2"]
    f, r, v, mx = (low[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    # low danger: mix novelty/lowE slightly better, harms/highF/unmet slightly worse; still far safer than fixed
    assert mx["mean_novelty_total"] > r["mean_novelty_total"]
    assert mx["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < f["mean_harms"]
    assert mx["mean_unmet_integral"] > r["mean_unmet_integral"] and mx["mean_unmet_integral"] < f["mean_unmet_integral"]
    assert mx["mean_high_fear_steps"] < 1 and mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    # full-rest value_aware low danger: unmet huge, harms above recover; no novelty gain vs fixed
    assert v["mean_novelty_total"] < f["mean_novelty_total"]
    assert v["mean_unmet_integral"] > f["mean_unmet_integral"] * 3
    assert v["mean_unmet_integral"] > r["mean_unmet_integral"] * 20
    assert v["mean_harms"] > r["mean_harms"]
    high = c["0.7"]
    f, r, v, mx = (high[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    # high danger: mix gains small novelty/lowE edge over recover at small harm/fear/unmet cost
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] and mx["mean_novelty_total"] < f["mean_novelty_total"]
    assert mx["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < r["mean_harms"] + 1
    assert mx["mean_harms"] < f["mean_harms"]
    assert mx["mean_high_fear_steps"] > r["mean_high_fear_steps"] and mx["mean_high_fear_steps"] < 2
    assert mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 20
    assert mx["mean_unmet_integral"] > r["mean_unmet_integral"] and mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.5
    # full-rest value_aware high danger: harms worse than fixed, unmet > 50, safe exploration near-zero
    assert v["mean_novelty_total"] < f["mean_novelty_total"]
    assert v["mean_harms"] > f["mean_harms"] and v["mean_harms"] > r["mean_harms"]
    assert v["mean_unmet_integral"] > 50
    assert v["mean_safe_explores"] < r["mean_safe_explores"] / 10
    print("fresh 100-seed danger robustness/large-refusal failure test passed")


def test_danger_robustness_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=103, steps=150, p_harm=0.70,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=103, steps=150, p_harm=0.70,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    assert a == b
    print("danger robustness reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_mix_matches_recover_with_small_tradeoffs_at_both_danger_ends()
    test_danger_robustness_reproducible()
