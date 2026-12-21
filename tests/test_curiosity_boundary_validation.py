"""Tests for fresh 100-seed pure curiosity-probe boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_curiosity_boundary_validation import run_curiosity_boundary_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_safe_value_reversals_pure_c04_relearns_not_clearly_better_than_mix3():
    h = run_curiosity_boundary_validation()
    for sec in ("danger", "switch"):
        for row in h[sec].values():
            for d in row.values():
                assert d["total_crashes"] == 0
    lh = h["switch"]["low_to_high"]
    rec, va, mix3, p4, p75 = (lh[k] for k in ("recover", "valueaware", "mix_period3", "pure_ct04", "pure_ct075"))
    assert va["mean_late_safe_explores"] == 0 and va["mean_unmet_integral"] > 20
    assert abs(va["mean_late_novelty_total"] - 6.457) < 0.05
    assert p4["mean_late_safe_explores"] > 25 and p4["mean_late_safe_explores"] > rec["mean_late_safe_explores"]
    assert p4["mean_late_novelty_total"] > rec["mean_late_novelty_total"]
    assert p4["mean_late_novelty_total"] > mix3["mean_late_novelty_total"]
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"]
    assert p4["mean_novelty_total"] < mix3["mean_novelty_total"] and mix3["mean_novelty_total"] - p4["mean_novelty_total"] < 0.15
    assert abs(p4["mean_harms"] - mix3["mean_harms"]) < 0.05
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 0.5
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_high_fear_steps"] < 1
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 1
    assert p75["mean_unmet_integral"] > p4["mean_unmet_integral"]
    hl = h["switch"]["high_to_low"]
    rec, va, mix3, p4, p75 = (hl[k] for k in ("recover", "valueaware", "mix_period3", "pure_ct04", "pure_ct075"))
    # pure ct.4 ~ mix3, slightly below recover; 40-seed "edge over mix3" does not replicate as a clear win
    assert p4["mean_novelty_total"] < rec["mean_novelty_total"] and rec["mean_novelty_total"] - p4["mean_novelty_total"] < 0.1
    assert abs(p4["mean_novelty_total"] - mix3["mean_novelty_total"]) < 0.05
    assert abs(p4["mean_harms"] - mix3["mean_harms"]) < 0.05
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 0.5
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_late_novelty_total"] < rec["mean_late_novelty_total"] and rec["mean_late_novelty_total"] - p4["mean_late_novelty_total"] < 0.1
    assert p75["mean_novelty_total"] > mix3["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 1
    assert p75["mean_unmet_integral"] > p4["mean_unmet_integral"]
    assert va["mean_harms"] > rec["mean_harms"] and va["mean_unmet_integral"] > rec["mean_unmet_integral"] * 10
    print("fresh 100-seed safe-value reversal boundary test passed")


def test_fresh_100_seed_danger_ends_pure_c04_small_tradeoff_vs_mix3_and_recover():
    h = run_curiosity_boundary_validation()["danger"]
    low = h["0.2"]
    rec, mix3, p4, p75 = (low[k] for k in ("recover", "mix_period3", "pure_ct04", "pure_ct075"))
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] + 0.1
    assert p4["mean_novelty_total"] > mix3["mean_novelty_total"]
    assert p4["mean_harms"] < mix3["mean_harms"]
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 0.5
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.5
    assert p4["mean_high_fear_steps"] < 1
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 0.4
    assert p75["mean_safe_explores"] < p4["mean_safe_explores"] - 3
    high = h["0.7"]
    rec, mix3, p4, p75 = (high[k] for k in ("recover", "mix_period3", "pure_ct04", "pure_ct075"))
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] + 0.1
    assert abs(p4["mean_harms"] - mix3["mean_harms"]) < 0.1
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 1
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_high_fear_steps"] > rec["mean_high_fear_steps"] and p4["mean_high_fear_steps"] < 1.5
    assert p75["mean_harms"] > rec["mean_harms"] + 1.5
    assert p75["mean_unmet_integral"] > p4["mean_unmet_integral"] * 1.2
    assert p75["mean_safe_explores"] < p4["mean_safe_explores"] - 5
    print("fresh 100-seed danger-end boundary test passed")


def test_curiosity_boundary_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=113, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125,
                                     caution_safe_decay=0.003, safe_value_threshold=0.06, mix_curiosity_threshold=0.40)
    b = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=113, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125,
                                     caution_safe_decay=0.003, safe_value_threshold=0.06, mix_curiosity_threshold=0.40)
    assert a == b
    print("curiosity-boundary validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_safe_value_reversals_pure_c04_relearns_not_clearly_better_than_mix3()
    test_fresh_100_seed_danger_ends_pure_c04_small_tradeoff_vs_mix3_and_recover()
    test_curiosity_boundary_validation_reproducible()
