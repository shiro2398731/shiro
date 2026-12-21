"""Tests for fresh 100-seed need-probe configuration validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_need_probe_validation import run_need_probe_validation  # noqa: E402
from src.L5_cognition.integrated_safety_exploration_research import simulate_safety_exploration  # noqa: E402


def test_fresh_100_seed_need_probe_tradeoff_curve_and_high_threshold_blowup():
    c = run_need_probe_validation()["configs"]
    for name, d in c.items():
        assert d["total_crashes"] == 0, name
    rec, p3, p5, p8c6, p8c9 = (c[k] for k in ("recover", "mix_p3_c85", "mix_p5_c4", "mix_p8_c6", "mix_p8_c9"))
    # default p3: modest novelty gain, small harm/unmet cost vs recover
    assert p3["mean_novelty_total"] > rec["mean_novelty_total"] + 0.3
    assert p3["mean_harms"] > rec["mean_harms"] and p3["mean_harms"] < rec["mean_harms"] + 1
    assert p3["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    # p5 low need threshold: very small novelty gain, smaller harm/unmet cost than p3
    assert p5["mean_novelty_total"] > rec["mean_novelty_total"]
    assert p5["mean_novelty_total"] < p3["mean_novelty_total"]
    assert p5["mean_harms"] < p3["mean_harms"]
    # p8 with moderate threshold: more novelty than p3 but clearly higher harms; unmet still controlled
    assert p8c6["mean_novelty_total"] > p3["mean_novelty_total"] + 0.3
    assert p8c6["mean_harms"] > p3["mean_harms"] + 1
    assert p8c6["mean_unmet_integral"] < 0.35
    assert p8c6["mean_safe_explores"] < p3["mean_safe_explores"]
    # p8 high threshold: novelty highest, harms highest, unmet explodes
    assert p8c9["mean_novelty_total"] > p8c6["mean_novelty_total"] + 0.5
    assert p8c9["mean_harms"] > p8c6["mean_harms"] + 0.5
    assert p8c9["mean_unmet_integral"] > 5
    assert p8c9["mean_unmet_integral"] > p3["mean_unmet_integral"] * 20
    assert p8c9["mean_high_fear_steps"] < 1 and p8c9["mean_high_fear_steps"] < p3["mean_high_fear_steps"] + 0.2
    # safety high-fear remains tiny throughout
    for d in c.values():
        assert d["mean_high_fear_steps"] < 1
    print("fresh 100-seed need-probe tradeoff/blow-up test passed")


def test_need_probe_validation_reproducible():
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=107, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                    mix_period=8, mix_curiosity_threshold=0.60)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=107, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                    mix_period=8, mix_curiosity_threshold=0.60)
    assert a == b
    print("need-probe validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_need_probe_tradeoff_curve_and_high_threshold_blowup()
    test_need_probe_validation_reproducible()
