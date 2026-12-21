"""Tests for fresh 100-seed longer harm-guard duration validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_harm_guard_duration_validation import run_harm_guard_duration_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_duration_smooth_curve_all_modes():
    s = run_harm_guard_duration_validation()["configs"]
    ks = ("20", "25", "30", "35", "40", "60")
    for mode, rows in s.items():
        for d in rows.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        for key in ("mean_harms", "mean_explores", "mean_avoids"):
            vals = [rows[k][key] for k in ks]
            assert all(b < a for a, b in zip(vals, vals[1:])), (mode, key, vals)
        for key in ("mean_rests", "mean_safe_probes"):
            vals = [rows[k][key] for k in ks]
            assert all(b > a for a, b in zip(vals, vals[1:])), (mode, key, vals)
        assert rows["60"]["mean_novelty"] > rows["40"]["mean_novelty"] > rows["30"]["mean_novelty"] > rows["20"]["mean_novelty"]
    # no discrete k30 threshold: k20->25 and k30->35 both give substantial harm drops
    for mode in ("nocare_no_postcare", "hard_with_postcare30", "g3_with_postcare30"):
        r = s[mode]
        assert r["20"]["mean_harms"] - r["25"]["mean_harms"] > 0.4
        assert r["30"]["mean_harms"] - r["35"]["mean_harms"] > 0.7
        assert r["40"]["mean_harms"] - r["60"]["mean_harms"] > 1.5
    # cares fall monotonically toward 1 under care modes; high-fear fixed by postcare30
    for mode, hf in (("hard_with_postcare30", 0.29), ("g3_with_postcare30", 0.94)):
        r = s[mode]
        vals = [r[k]["mean_cares"] for k in ks]
        assert all(b < a for a, b in zip(vals, vals[1:]))
        for k in ks:
            assert abs(r[k]["mean_high_fear_steps"] - hf) < 0.05
    print("fresh 100-seed duration smooth-curve all-modes test passed")


def test_fresh_100_seed_duration_anchors_and_k60_cost():
    s = run_harm_guard_duration_validation()["configs"]
    n, h, g = (s[k] for k in ("nocare_no_postcare", "hard_with_postcare30", "g3_with_postcare30"))
    assert abs(n["0"]["mean_harms"] - 13.87) < 0.05 and abs(n["25"]["mean_harms"] - 11.40) < 0.05
    assert abs(n["30"]["mean_harms"] - 9.82) < 0.05 and abs(n["35"]["mean_harms"] - 8.81) < 0.05
    assert abs(n["60"]["mean_harms"] - 5.91) < 0.05 and abs(n["60"]["mean_novelty"] - 16.93) < 0.05
    assert n["60"]["mean_rests"] > 249 and n["60"]["mean_explores"] < 13 and n["60"]["mean_avoids"] < 24
    assert abs(h["0"]["mean_harms"] - 11.06) < 0.05 and abs(h["25"]["mean_harms"] - 10.07) < 0.05
    assert abs(h["60"]["mean_harms"] - 5.76) < 0.05 and h["60"]["mean_cares"] < 1.05
    assert abs(g["0"]["mean_harms"] - 11.24) < 0.05 and abs(g["25"]["mean_harms"] - 10.21) < 0.05
    assert abs(g["60"]["mean_harms"] - 5.76) < 0.05 and g["60"]["mean_cares"] < 1.05
    assert h["60"]["mean_explores"] < 12.7 and g["60"]["mean_explores"] < 12.7
    assert h["60"]["mean_rests"] > 263 and g["60"]["mean_rests"] > 263
    print("fresh 100-seed duration anchors/k60-cost test passed")


def test_harm_guard_duration_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=60)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("harm-guard duration validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_duration_smooth_curve_all_modes()
    test_fresh_100_seed_duration_anchors_and_k60_cost()
    test_harm_guard_duration_validation_reproducible()
