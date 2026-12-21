"""Tests for fresh 100-seed value-aware mixed safe fallback validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_mix_validation import run_mix_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_value_aware_mix_small_gain_and_small_protection_cost():
    v = run_mix_validation()["safe_values"]
    for sn, row in v.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (sn, name)
    low = v["0.02"]
    f, r, va, mx = (low[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    # true but modest novelty gain vs recover; still below full-rest value_aware/fixed
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] + 0.3
    assert mx["mean_novelty_total"] < va["mean_novelty_total"]
    assert mx["mean_novelty_total"] < f["mean_novelty_total"]
    # unmet stays near recover (no blow-up like full-rest)
    assert mx["mean_unmet_integral"] > r["mean_unmet_integral"]
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.5
    assert mx["mean_unmet_integral"] < va["mean_unmet_integral"] / 20
    # small safety costs: harms slightly above recover, far below fixed; high fear still near zero
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < r["mean_harms"] + 1
    assert mx["mean_harms"] < f["mean_harms"]
    assert mx["mean_high_fear_steps"] > r["mean_high_fear_steps"]
    assert mx["mean_high_fear_steps"] < 1 and mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    # fewer low-energy steps, more risky/fewer safe than recover but staying between recover/fixed
    assert mx["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    assert mx["mean_risky_explores"] > r["mean_risky_explores"] and mx["mean_risky_explores"] < f["mean_risky_explores"]
    assert mx["mean_safe_explores"] < r["mean_safe_explores"] and mx["mean_safe_explores"] > f["mean_safe_explores"] + 10
    assert mx["mean_caution"] < r["mean_caution"]
    # at/above threshold .12/.30, mix equals recover exactly
    for sn in ("0.12", "0.3"):
        row = v[sn]
        rec, m2 = row["adaptive_recover"], row["adaptive_value_mix"]
        for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms", "mean_unmet_integral",
                       "mean_low_energy_steps", "mean_risky_explores", "mean_safe_explores", "mean_caution"):
            assert abs(m2[metric] - rec[metric]) < 1e-9, (sn, metric)
    print("fresh 100-seed value-aware mix validation test passed")


def test_mix_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=97, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=97, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    assert a == b
    print("mix validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_value_aware_mix_small_gain_and_small_protection_cost()
    test_mix_validation_reproducible()
