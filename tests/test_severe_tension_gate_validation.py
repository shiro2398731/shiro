"""Tests for fresh 100-seed severe/soft tension-gate validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_severe_tension_gate_validation import run_severe_tension_gate_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_pure_high_tension_gate_near_fear_only_no_soothe_hijack():
    sw = run_severe_tension_gate_validation()["fear"]
    row = sw["0.1"]
    for d in row.values():
        assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        if d is row["nocare"]:
            assert d["mean_final_tension"] > 0.3
        else:
            assert d["mean_final_tension"] < 0.03
    n, hg, hf, sg, sf = (row[k] for k in ("nocare", "hard_gate", "hard_fear_only",
                                          "soft_g3_gate", "soft_g3_fear_only"))
    # tension gate vs fear-only is near-equivalent at pure high tension; tension resolved either way
    assert hg["mean_high_fear_steps"] < 0.3 and hf["mean_high_fear_steps"] < 0.2
    assert abs(hg["mean_high_fear_steps"] - hf["mean_high_fear_steps"]) < 0.25
    assert abs(hg["mean_cares"] - hf["mean_cares"]) < 1.5 and abs(hg["mean_harms"] - hf["mean_harms"]) < 0.2
    assert abs(sg["mean_high_fear_steps"] - sf["mean_high_fear_steps"]) < 0.25
    assert abs(sg["mean_cares"] - sf["mean_cares"]) < 1.5 and abs(sg["mean_harms"] - sf["mean_harms"]) < 0.2
    # mechanism check with deterministic seed0: one care then soothe takes over; no repeated care
    sim = simulate_grounded_loop(seed=0, steps=12, initial_tension=0.90, initial_fear=0.10,
                                 initial_care_available=0.80, care_mode="severe_graded")
    assert sim["actions"][0] == "seek_care" and sim["actions"][1] == "soothe", sim["actions"]
    print("fresh 100-seed pure high-tension gate test passed")


def test_fresh_100_seed_tension_gate_helps_with_moderate_and_high_fear():
    sw = run_severe_tension_gate_validation()["fear"]
    for f in ("0.4", "0.7"):
        row = sw[f]
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, hg, hf, sg, sf = (row[k] for k in ("nocare", "hard_gate", "hard_fear_only",
                                              "soft_g3_gate", "soft_g3_fear_only"))
        # soft gate helps moderate/high-fear relief at essentially the same cost
        assert sg["mean_high_fear_steps"] < sf["mean_high_fear_steps"] - 0.5
        assert sg["mean_unmet"] < sf["mean_unmet"] - 0.03
        assert abs(sg["mean_cares"] - sf["mean_cares"]) < 1.0 and abs(sg["mean_harms"] - sf["mean_harms"]) < 0.2
        assert hg["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
        assert sg["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
        if f == "0.4":
            # at moderate fear the tension gate also helps hard severe
            assert hg["mean_high_fear_steps"] < hf["mean_high_fear_steps"] - 0.5
            assert hg["mean_unmet"] < hf["mean_unmet"] - 0.03
            assert abs(hg["mean_cares"] - hf["mean_cares"]) < 1.0 and abs(hg["mean_harms"] - hf["mean_harms"]) < 0.2
        else:
            # high fear already triggers: hard tension gate equals fear-only exactly
            assert hg == hf
            assert sf["mean_high_fear_steps"] - sg["mean_high_fear_steps"] > 0.5
    print("fresh 100-seed tension-gate helps moderate/high fear test passed")


def test_severe_tension_gate_validation_reproducible():
    a = simulate_grounded_loop(seed=1007, steps=150, initial_tension=0.90, initial_fear=0.40,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=3.0)
    b = simulate_grounded_loop(seed=1007, steps=150, initial_tension=0.90, initial_fear=0.40,
                               initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=3.0)
    assert a == b
    print("severe tension gate validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_pure_high_tension_gate_near_fear_only_no_soothe_hijack()
    test_fresh_100_seed_tension_gate_helps_with_moderate_and_high_fear()
    test_severe_tension_gate_validation_reproducible()
