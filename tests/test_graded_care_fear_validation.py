"""Tests for fresh 100-seed graded care initial-fear validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_graded_care_fear_validation import run_graded_care_fear_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_relief_grows_with_fear_while_cost_is_roughly_flat():
    out = run_graded_care_fear_validation()
    fears = ["0.1", "0.3", "0.5", "0.7", "0.9"]
    c = out["configs"]
    for row in c.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            assert d["mean_high_fear_steps"] < 25
    base_hf = [c[f]["0.0"]["mean_high_fear_steps"] for f in fears]
    base_unmet = [c[f]["0.0"]["mean_unmet"] for f in fears]
    assert all(b > a for a, b in zip(base_hf, base_hf[1:])), base_hf
    assert all(b > a for a, b in zip(base_unmet, base_unmet[1:])), base_unmet
    hf_gain = [c[f]["0.0"]["mean_high_fear_steps"] - c[f]["0.6"]["mean_high_fear_steps"] for f in fears]
    unmet_gain = [c[f]["0.0"]["mean_unmet"] - c[f]["0.6"]["mean_unmet"] for f in fears]
    assert all(b > a for a, b in zip(hf_gain, hf_gain[1:])), hf_gain
    assert hf_gain[0] < 0.2 and hf_gain[-1] > 15
    assert all(u >= -1e-9 for u in unmet_gain), unmet_gain
    assert unmet_gain[0] < 0.01 and unmet_gain[1] < 0.01
    assert unmet_gain[2] < unmet_gain[3] < unmet_gain[4] and unmet_gain[-1] > 2
    for f in fears:
        a, b = c[f]["0.0"], c[f]["0.6"]
        assert b["mean_cares"] > 90
        assert 9 < b["mean_harms"] - a["mean_harms"] < 12
        assert 1.2 < a["mean_novelty"] - b["mean_novelty"] < 1.8
        assert b["mean_safe_probes"] < a["mean_safe_probes"] / 5
        assert b["mean_rests"] > a["mean_rests"] + 60
        assert b["mean_explores"] > a["mean_explores"] + 20
    # higher dose .8: for moderate/high fear further lowers highF/unmet; costs rise (novelty down, harms/cares up)
    for f in fears:
        a, b = c[f]["0.6"], c[f]["0.8"]
        if f != "0.1":
            assert b["mean_high_fear_steps"] < a["mean_high_fear_steps"], (f, a["mean_high_fear_steps"], b["mean_high_fear_steps"])
        assert b["mean_unmet"] <= a["mean_unmet"] + 1e-9
        assert b["mean_harms"] > a["mean_harms"]
        assert b["mean_novelty"] < a["mean_novelty"]
        assert b["mean_cares"] > a["mean_cares"]
        assert b["mean_safe_probes"] < a["mean_safe_probes"]
        assert b["mean_rests"] > a["mean_rests"]
    print("fresh 100-seed graded care initial-fear test passed")


def test_graded_care_fear_validation_reproducible():
    a = simulate_grounded_loop(seed=1005, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.60, care_mode="graded_probability")
    b = simulate_grounded_loop(seed=1005, steps=150, initial_fear=0.70, p_harm=0.45,
                               initial_care_available=0.60, care_mode="graded_probability")
    assert a == b
    print("graded care fear validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_relief_grows_with_fear_while_cost_is_roughly_flat()
    test_graded_care_fear_validation_reproducible()
