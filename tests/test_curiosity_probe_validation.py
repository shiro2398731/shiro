"""Tests for fresh 100-seed pure curiosity-probe validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_curiosity_validation import run_curiosity_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_pure_curiosity_threshold_tradeoff_and_mix3_comparison():
    h = run_curiosity_validation()
    rec, mix3 = h["recover"], h["mix_period3"]
    th = h["thresholds"]
    for d in list(th.values()) + [rec, mix3]:
        assert d["total_crashes"] == 0
        assert d["mean_high_fear_steps"] < 1
        assert d["mean_unmet_integral"] < 0.35
    p4 = th["0.4"]
    # ct.4 vs recover: modest novelty gain, smaller harm cost than mix3, tiny unmet cost
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] + 0.3
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 1
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_low_energy_steps"] < rec["mean_low_energy_steps"]
    # vs period3 mix: ~same novelty, lower harms, slightly higher highF/lowE; not a clear win
    assert abs(p4["mean_novelty_total"] - mix3["mean_novelty_total"]) < 0.1
    assert p4["mean_harms"] < mix3["mean_harms"]
    assert p4["mean_high_fear_steps"] > mix3["mean_high_fear_steps"]
    assert p4["mean_low_energy_steps"] > mix3["mean_low_energy_steps"]
    assert abs(p4["mean_unmet_integral"] - mix3["mean_unmet_integral"]) < 0.02
    # monotonic trade-off across thresholds .4 -> .75 on fresh seeds
    order = ["0.4", "0.45", "0.5", "0.55", "0.6", "0.75"]
    for metric, direction in (("mean_novelty_total", 1), ("mean_harms", 1), ("mean_risky_explores", 1),
                              ("mean_safe_explores", -1), ("mean_unmet_integral", 1)):
        vals = [th[k][metric] for k in order]
        if direction > 0:
            assert all(b > a for a, b in zip(vals, vals[1:])), (metric, vals)
        else:
            assert all(b < a for a, b in zip(vals, vals[1:])), (metric, vals)
    p75 = th["0.75"]
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 2
    assert p75["mean_safe_explores"] < p4["mean_safe_explores"] - 10
    assert p75["mean_unmet_integral"] < 0.35
    print("fresh 100-seed pure curiosity-probe tradeoff test passed")


def test_curiosity_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=109, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_curiosity_threshold=0.40)
    b = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=109, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_curiosity_threshold=0.40)
    assert a == b
    print("curiosity-probe validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_pure_curiosity_threshold_tradeoff_and_mix3_comparison()
    test_curiosity_validation_reproducible()
