"""Tests for fresh 100-seed protection-window boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_protection_boundary_validation import run_protection_boundary_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_protection_k30_holds_all_cells():
    b = run_protection_boundary_validation()["boundary"]
    assert set(b["danger"]) == {"0.2", "0.45", "0.7"}
    assert set(b["initial_fear"]) == {"0.1", "0.3", "0.5", "0.7", "0.9"}
    assert set(b["energy"]) == {"0.15", "0.5", "0.8"}
    for section, groups in b.items():
        for key, g in groups.items():
            n = g["nocare"]
            assert n["total_crashes"] == 0 and n["mean_low_energy_steps"] == 0
            for mode in ("hard", "soft_g3"):
                x0, x30 = g[mode]["0"], g[mode]["30"]
                assert x30["total_crashes"] == 0 and x30["mean_low_energy_steps"] == 0
                assert x30["mean_harms"] < n["mean_harms"] and x30["mean_harms"] < x0["mean_harms"]
                assert x30["mean_high_fear_steps"] <= x0["mean_high_fear_steps"] + 0.02
                assert x30["mean_novelty"] > n["mean_novelty"] - 0.35
                assert x30["mean_rests"] > n["mean_rests"] and x30["mean_rests"] > x0["mean_rests"]
                assert x30["mean_explores"] < n["mean_explores"] and x30["mean_explores"] < x0["mean_explores"]
                assert x30["mean_safe_probes"] > x0["mean_safe_probes"]
    print("fresh 100-seed protection k30 all-cell boundary test passed")


def test_fresh_100_seed_protection_k30_anchor_values():
    b = run_protection_boundary_validation()["boundary"]
    d = b["danger"]
    assert abs(d["0.2"]["nocare"]["mean_harms"] - 10.15) < 0.05
    assert abs(d["0.2"]["hard"]["30"]["mean_harms"] - 9.13) < 0.05
    assert abs(d["0.2"]["soft_g3"]["30"]["mean_harms"] - 9.31) < 0.05
    assert abs(d["0.7"]["nocare"]["mean_harms"] - 15.36) < 0.05
    assert abs(d["0.7"]["hard"]["30"]["mean_harms"] - 11.63) < 0.05
    assert abs(d["0.7"]["soft_g3"]["30"]["mean_harms"] - 11.88) < 0.05
    assert d["0.7"]["hard"]["30"]["mean_novelty"] > d["0.7"]["nocare"]["mean_novelty"]
    f = b["initial_fear"]
    assert abs(f["0.1"]["nocare"]["mean_harms"] - 14.76) < 0.05
    assert abs(f["0.1"]["hard"]["30"]["mean_harms"] - 11.86) < 0.05
    assert abs(f["0.1"]["hard"]["30"]["mean_high_fear_steps"] - 0.24) < 0.02
    assert f["0.1"]["hard"]["30"]["mean_rests"] > f["0.1"]["nocare"]["mean_rests"] + 100
    assert f["0.1"]["hard"]["30"]["mean_explores"] < f["0.1"]["nocare"]["mean_explores"] - 5
    e = b["energy"]
    assert abs(e["0.8"]["nocare"]["mean_harms"] - 13.87) < 0.05
    assert abs(e["0.8"]["hard"]["30"]["mean_harms"] - 11.06) < 0.05
    assert abs(e["0.8"]["soft_g3"]["30"]["mean_harms"] - 11.24) < 0.05
    assert e["0.15"]["hard"]["30"]["mean_high_fear_steps"] < e["0.15"]["hard"]["0"]["mean_high_fear_steps"] - 0.5
    print("fresh 100-seed protection k30 anchor-values test passed")


def test_protection_boundary_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded",
                               post_care_protect_steps=30)
    b = simulate_grounded_loop(seed=1007, steps=150, p_harm=0.70, initial_fear=0.70,
                               initial_care_available=0.80, care_mode="severe_graded",
                               post_care_protect_steps=30)
    assert a == b
    print("protection boundary validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_protection_k30_holds_all_cells()
    test_fresh_100_seed_protection_k30_anchor_values()
    test_protection_boundary_validation_reproducible()
