"""Tests for fresh 100-seed grounded-action care-mode validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_care_mode_validation import run_care_mode_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_distress_first_care_relief_trades_protection_and_novelty():
    c = run_care_mode_validation()["configs"]
    for name, d in c.items():
        assert d["total_crashes"] == 0, name
        assert d["mean_low_energy_steps"] == 0, name
    nocare = c["fear070_care0"]
    old = c["fear070_care080_distress_first"]
    # distress relief replicates
    assert old["mean_high_fear_steps"] < 1 and old["mean_unmet"] < 0.05
    assert old["mean_high_fear_steps"] < nocare["mean_high_fear_steps"] / 10
    assert old["mean_unmet"] < nocare["mean_unmet"] / 10
    # protection bypass, more exposure, more rest, less novelty
    assert old["mean_safe_probes"] == 0 and nocare["mean_safe_probes"] > 70
    assert old["mean_avoids"] == 0 and nocare["mean_avoids"] > 180
    assert old["mean_cares"] > 100
    assert old["mean_explores"] > nocare["mean_explores"] + 20
    assert old["mean_harms"] > nocare["mean_harms"] + 10
    assert old["mean_rests"] > nocare["mean_rests"] + 100
    assert old["mean_novelty"] < nocare["mean_novelty"] - 1
    # default start with care available: same mixed/negative pattern
    d0 = c["default_care0"]
    d_old = c["default_care080_distress_first"]
    assert d_old["mean_cares"] > 100 and d_old["mean_safe_probes"] == 0
    assert d_old["mean_harms"] > d0["mean_harms"] + 10
    assert d_old["mean_novelty"] < d0["mean_novelty"] - 1
    assert d_old["mean_rests"] > d0["mean_rests"] + 100
    print("fresh 100-seed distress-first care negative test passed")


def test_fresh_100_seed_tension_only_after_safety_preserves_protection_but_barely_helps():
    c = run_care_mode_validation()["configs"]
    nocare = c["fear070_care0"]
    new = c["fear070_care080_tension_only_after_safety"]
    for key, tol in (("mean_novelty", 0.1), ("mean_harms", 0.1), ("mean_high_fear_steps", 0.1),
                     ("mean_unmet", 0.01), ("mean_safe_probes", 0.5), ("mean_avoids", 0.5)):
        assert abs(new[key] - nocare[key]) < tol, (key, new[key], nocare[key])
    assert new["mean_safe_probes"] > 70 and new["mean_avoids"] > 180
    assert 0 < new["mean_cares"] < 5 and new["mean_soothes"] == 0
    # default start: near-neutral; rare care substitutes for self-soothe
    d0 = c["default_care0"]
    dn = c["default_care080_tension_only_after_safety"]
    assert abs(dn["mean_novelty"] - d0["mean_novelty"]) < 0.1
    assert abs(dn["mean_harms"] - d0["mean_harms"]) < 0.1
    assert abs(dn["mean_high_fear_steps"] - d0["mean_high_fear_steps"]) < 0.01
    assert dn["mean_soothes"] == 0 and 0 < dn["mean_cares"] < 5
    assert dn["mean_safe_probes"] > 60 and dn["mean_avoids"] > 180
    # high tension: mild early relief, small novelty/harm trade, no distress flags
    t = c["tension085_care080_tension_only_after_safety"]
    assert t["mean_high_fear_steps"] == 0 and t["mean_unmet"] == 0
    assert 5 < t["mean_cares"] < 8
    assert t["mean_novelty"] < d0["mean_novelty"] and d0["mean_novelty"] - t["mean_novelty"] < 0.15
    assert t["mean_harms"] > d0["mean_harms"] and t["mean_harms"] < d0["mean_harms"] + 0.3
    print("fresh 100-seed tension-only care-mode modest-effect test passed")


def test_care_mode_validation_reproducible():
    a = simulate_grounded_loop(seed=1001, steps=120, initial_fear=0.70, initial_care_available=0.80)
    b = simulate_grounded_loop(seed=1001, steps=120, initial_fear=0.70, initial_care_available=0.80)
    assert a == b
    print("care-mode validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_distress_first_care_relief_trades_protection_and_novelty()
    test_fresh_100_seed_tension_only_after_safety_preserves_protection_but_barely_helps()
    test_care_mode_validation_reproducible()
