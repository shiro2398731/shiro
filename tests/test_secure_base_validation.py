"""Tests for fresh 100-seed secure-base care x exploration validation."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_secure_base_validation import run_secure_validation  # noqa: E402
from src.L5_cognition.secure_base_exploration_research import simulate_secure_base  # noqa: E402


def test_fresh_100_seed_secure_base_reliable_unreliable_and_switch():
    c = run_secure_validation()["cases"]
    reli, unrel = c["reliable"], c["unreliable"]
    down, up = c["down_85_to_15"], c["up_15_to_85"]
    # all polish crash-free in this benign toy
    for case in c.values():
        for p in ("no_care", "always_seek", "trust_window"):
            assert case[p]["total_crashes"] == 0
    # reliable: secure-base effect replicates; trust pays small noise cost vs always-seek only
    no, seek, trust = reli["no_care"], reli["always_seek"], reli["trust_window"]
    assert trust["mean_novelty_total"] > no["mean_novelty_total"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 5
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"] / 3
    assert trust["mean_unmet_integral"] < no["mean_unmet_integral"] / 5
    assert trust["mean_seeks"] > 10 and trust["mean_care_successes"] > 10
    assert seek["mean_novelty_total"] > no["mean_novelty_total"]
    # unreliable: always-seek collapse; trust learns with small but real overhead vs no_care
    no, seek, trust = unrel["no_care"], unrel["always_seek"], unrel["trust_window"]
    assert seek["mean_low_energy_steps"] > 50 and seek["mean_high_fear_steps"] > 150
    assert seek["mean_novelty_total"] < no["mean_novelty_total"] - 5
    assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 10
    assert trust["mean_low_energy_steps"] < seek["mean_low_energy_steps"] * 0.75
    assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 5
    assert trust["mean_low_energy_steps"] > no["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > no["mean_high_fear_steps"]
    assert trust["mean_novelty_total"] < no["mean_novelty_total"]
    # switch-down: trust still beats no_care overall and avoids always-seek collapse
    no, seek, trust = down["no_care"], down["always_seek"], down["trust_window"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"]
    assert trust["mean_unmet_integral"] < no["mean_unmet_integral"]
    assert trust["mean_novelty_total"] > no["mean_novelty_total"]
    assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 8
    # switch-up: trust avoids collapse and even edges no_care on low-energy steps,
    # but residual fear/unmet/novelty cost vs no_care remains
    no, seek, trust = up["no_care"], up["always_seek"], up["trust_window"]
    assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 8
    assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 3
    assert trust["mean_low_energy_steps"] <= no["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > no["mean_high_fear_steps"]
    assert trust["mean_unmet_integral"] > no["mean_unmet_integral"]
    assert trust["mean_novelty_total"] < no["mean_novelty_total"]
    print("fresh 100-seed secure-base validation test passed")


def test_secure_base_reproducibility():
    a = simulate_secure_base("trust_window", seed=31, steps=150, p_care=0.85)
    b = simulate_secure_base("trust_window", seed=31, steps=150, p_care=0.85)
    assert a == b
    print("secure-base reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_secure_base_reliable_unreliable_and_switch()
    test_secure_base_reproducibility()
