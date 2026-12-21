"""Tests for fresh 100-seed threat-frequency validation of secure-base toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_threat_validation import run_threat_validation  # noqa: E402
from src.L5_cognition.secure_base_exploration_research import simulate_secure_base  # noqa: E402


def test_fresh_100_seed_threat_frequency_boundary_replicates():
    r = run_threat_validation()["regimes"]
    low, mid, high = r["0.03"], r["0.08"], r["0.15"]
    for regime in r.values():
        for d in regime.values():
            assert d["total_crashes"] == 0
    # low threat: floor / near-equivalence; trust does NOT gain novelty over no_care
    vals = [low[p]["mean_low_energy_steps"] for p in low]
    assert max(vals) < 1
    assert max(low[p]["mean_high_fear_steps"] for p in low) < 0.1
    assert max(low[p]["mean_unmet_integral"] for p in low) < 0.05
    nv = [low[p]["mean_novelty_total"] for p in low]
    assert max(nv) - min(nv) < 0.05
    assert low["trust_window"]["mean_novelty_total"] <= low["no_care"]["mean_novelty_total"] + 0.01
    # moderate: secure-base effect replicates
    assert mid["trust_window"]["mean_novelty_total"] > mid["no_care"]["mean_novelty_total"] + 0.3
    assert mid["trust_window"]["mean_low_energy_steps"] < mid["no_care"]["mean_low_energy_steps"] / 5
    assert mid["trust_window"]["mean_high_fear_steps"] < mid["no_care"]["mean_high_fear_steps"] / 3
    assert mid["trust_window"]["mean_unmet_integral"] < mid["no_care"]["mean_unmet_integral"] / 5
    # high threat: collapse of no_care; oracle always-seek best; trust pays amplified noise cost
    no, seek, trust = high["no_care"], high["always_seek"], high["trust_window"]
    assert no["mean_low_energy_steps"] > 100 and no["mean_high_fear_steps"] > 50
    assert no["mean_unmet_integral"] > 40 and no["mean_novelty_total"] < 10
    assert seek["mean_low_energy_steps"] < 5 and seek["mean_high_fear_steps"] < 5
    assert seek["mean_novelty_total"] > 13.5
    assert trust["mean_low_energy_steps"] > 3 * seek["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > 2 * seek["mean_high_fear_steps"]
    assert trust["mean_unmet_integral"] > 5 * seek["mean_unmet_integral"]
    assert trust["mean_novelty_total"] < seek["mean_novelty_total"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 4
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"] / 4
    assert trust["mean_novelty_total"] > no["mean_novelty_total"] + 5
    assert trust["mean_self_soothes"] > 10
    print("fresh 100-seed threat-frequency boundary test passed")


def test_threat_validation_reproducible():
    a = simulate_secure_base("trust_window", seed=41, steps=150, p_care=0.85, p_threat=0.15)
    b = simulate_secure_base("trust_window", seed=41, steps=150, p_care=0.85, p_threat=0.15)
    assert a == b
    print("threat validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_threat_frequency_boundary_replicates()
    test_threat_validation_reproducible()
