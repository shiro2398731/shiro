"""Tests for fresh 100-seed harm-guard duration tail validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_harm_guard_duration_tail_validation import run_harm_guard_duration_tail_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_duration_tail_k60_cuts_worst_case_harms():
    t = run_harm_guard_duration_tail_validation()["tail"]
    for mode, rows in t.items():
        assert set(rows) == {"0", "20", "30", "60"}
        for row in rows.values():
            for d in row.values():
                assert d["min"] <= d["median"] <= d["p90"] <= d["max"]
    n, h, g = (t[k] for k in ("nocare", "hard", "g3"))
    # harms medians descend and k60 worst-case is 6-7
    for row in (n, h, g):
        m = [row[k]["harms"]["median"] for k in ("0", "20", "30", "60")]
        assert m[0] >= m[1] > m[2] > m[3]
        assert row["60"]["harms"]["median"] == 6.0 and row["60"]["harms"]["p90"] <= 6.01
        assert row["60"]["harms"]["max"] <= 7.01 and row["60"]["harms"]["min"] >= 5.0
        assert row["0"]["harms"]["max"] >= 12.0
    assert n["0"]["harms"]["max"] == 16.0 and n["60"]["harms"]["max"] == 7.0
    assert n["30"]["harms"]["max"] == 11.0 and h["30"]["harms"]["max"] == 11.0 and g["30"]["harms"]["max"] == 11.0
    # novelty worst-case floor rises at k60
    assert n["60"]["novelty"]["min"] > n["0"]["novelty"]["min"] + 0.5
    assert h["60"]["novelty"]["min"] > h["0"]["novelty"]["min"] + 0.5
    assert g["60"]["novelty"]["min"] > g["0"]["novelty"]["min"] + 0.5
    print("fresh 100-seed duration-tail harm/novelty floors test passed")


def test_fresh_100_seed_duration_tail_residual_high_fear_and_extreme_cost():
    t = run_harm_guard_duration_tail_validation()["tail"]
    n, h, g = (t[k] for k in ("nocare", "hard", "g3"))
    # high-fear tails do not improve with longer duration (hard max2/p901, g3 max9/p903, no-care max16->14 only)
    for k in ("0", "20", "30", "60"):
        assert h[k]["high_fear_steps"]["max"] == 2.0 and h[k]["high_fear_steps"]["p90"] == 1.0
        assert g[k]["high_fear_steps"]["max"] == 9.0 and g[k]["high_fear_steps"]["p90"] == 3.0
    assert n["0"]["high_fear_steps"]["max"] == 16.0 and n["60"]["high_fear_steps"]["max"] == 14.0
    assert n["20"]["high_fear_steps"]["max"] == 16.0
    # k60 costs: safe-probe floor >90, rest median >240, explore extreme (median<=13, max<=22)
    for row in (n, h, g):
        assert row["60"]["safe_probes"]["min"] > 90.0
        assert row["60"]["rests"]["median"] > 240.0 and row["60"]["rests"]["max"] > 270.0
        assert row["60"]["explores"]["median"] <= 13.0 and row["60"]["explores"]["max"] <= 22.0
        assert row["60"]["explores"]["min"] <= 8.0
        assert row["0"]["explores"]["max"] >= 33.0
    # care triggers: hard exactly1 all runs; g3 median/mean~1 but range0-2 (not strictly every run=1)
    assert h["60"]["cares"]["min"] == h["60"]["cares"]["max"] == 1.0
    assert g["60"]["cares"]["median"] == 1.0 and g["60"]["cares"]["min"] == 0.0 and g["60"]["cares"]["max"] == 2.0
    assert h["0"]["cares"]["min"] >= 6.0 and g["0"]["cares"]["min"] >= 6.0
    print("fresh 100-seed duration-tail residual-fear/extreme-cost test passed")


def test_duration_tail_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=60)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("duration-tail validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_duration_tail_k60_cuts_worst_case_harms()
    test_fresh_100_seed_duration_tail_residual_high_fear_and_extreme_cost()
    test_duration_tail_validation_reproducible()
