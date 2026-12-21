"""Tests for fresh 100-seed harm-guard boundary validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_harm_guard_boundary_validation import run_harm_guard_boundary_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_harm_guard_grid_all_cells():
    b = run_harm_guard_boundary_validation()["boundary"]
    assert set(b["danger"]) == {"0.2", "0.45", "0.7"}
    assert set(b["initial_fear"]) == {"0.1", "0.5", "0.9"}
    assert set(b["energy"]) == {"0.15", "0.5", "0.8"}
    for section, cells in b.items():
        for key, g in cells.items():
            for d in g.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            n = g["nocare_none"]
            nh = g["nocare_harm30"]
            h0, hb = g["hard_none"], g["hard_both30"]
            g0, gb = g["g3_none"], g["g3_both30"]
            assert nh["mean_harms"] < n["mean_harms"] - 2
            assert hb["mean_harms"] < h0["mean_harms"] - 2 and hb["mean_harms"] < n["mean_harms"]
            assert gb["mean_harms"] < g0["mean_harms"] - 2 and gb["mean_harms"] < n["mean_harms"]
            assert hb["mean_high_fear_steps"] <= h0["mean_high_fear_steps"] + 0.02
            assert gb["mean_high_fear_steps"] <= g0["mean_high_fear_steps"] + 0.02
            assert nh["mean_rests"] > n["mean_rests"] + 20 and nh["mean_explores"] < n["mean_explores"] - 5
            for x0, xb in ((h0, hb), (g0, gb)):
                assert xb["mean_rests"] > x0["mean_rests"] and xb["mean_explores"] < x0["mean_explores"]
                assert xb["mean_safe_probes"] > x0["mean_safe_probes"] and xb["mean_cares"] < x0["mean_cares"]
            if section == "danger" and key == "0.2":
                assert nh["mean_novelty"] < n["mean_novelty"] - 0.2
                assert hb["mean_novelty"] < h0["mean_novelty"] - 0.2
                assert gb["mean_novelty"] < g0["mean_novelty"] - 0.2
            else:
                assert nh["mean_novelty"] > n["mean_novelty"] - 0.05
                assert hb["mean_novelty"] > h0["mean_novelty"]
                assert gb["mean_novelty"] > g0["mean_novelty"]
    print("fresh 100-seed harm-guard boundary all-cell test passed")


def test_fresh_100_seed_harm_guard_anchors_and_residuals():
    b = run_harm_guard_boundary_validation()["boundary"]
    low = b["danger"]["0.2"]
    assert abs(low["nocare_none"]["mean_harms"] - 10.15) < 0.05
    assert abs(low["nocare_harm30"]["mean_harms"] - 6.72) < 0.05
    assert abs(low["hard_both30"]["mean_harms"] - 6.53) < 0.05
    assert abs(low["g3_both30"]["mean_harms"] - 6.52) < 0.05
    assert low["hard_both30"]["mean_novelty"] < low["hard_none"]["mean_novelty"] - 0.4
    high = b["danger"]["0.7"]
    assert abs(high["nocare_none"]["mean_harms"] - 15.36) < 0.05
    assert abs(high["hard_both30"]["mean_harms"] - 10.67) < 0.05
    assert abs(high["g3_both30"]["mean_harms"] - 10.74) < 0.05
    f9 = b["initial_fear"]["0.9"]
    assert abs(f9["hard_both30"]["mean_high_fear_steps"] - 2.94) < 0.05
    assert abs(f9["g3_both30"]["mean_high_fear_steps"] - 4.98) < 0.05
    assert f9["hard_both30"]["mean_high_fear_steps"] > 1.5
    e15 = b["energy"]["0.15"]
    assert abs(e15["hard_both30"]["mean_high_fear_steps"] - 2.44) < 0.05
    assert abs(e15["g3_both30"]["mean_high_fear_steps"] - 3.74) < 0.05
    assert e15["hard_both30"]["mean_high_fear_steps"] > 1.5
    f1 = b["initial_fear"]["0.1"]
    assert f1["hard_both30"]["mean_high_fear_steps"] < 0.02 and f1["g3_both30"]["mean_high_fear_steps"] < 0.02
    assert f1["hard_both30"]["mean_harms"] < f1["hard_none"]["mean_harms"] - 5
    print("fresh 100-seed harm-guard anchors/residuals test passed")


def test_harm_guard_boundary_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.90, p_harm=0.45, initial_care_available=0.80,
              care_mode="severe_graded", post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("harm guard boundary validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_harm_guard_grid_all_cells()
    test_fresh_100_seed_harm_guard_anchors_and_residuals()
    test_harm_guard_boundary_validation_reproducible()
