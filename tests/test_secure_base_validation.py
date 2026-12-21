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


def test_fresh_100_seed_dual_equals_window4_and_window2_does_not_win_up():
    c = run_secure_validation()["cases"]
    reli, unrel = c["reliable"], c["unreliable"]
    down, up = c["down_85_to_15"], c["up_15_to_85"]
    for case in c.values():
        for name in ("no_care", "always_seek", "trust_window", "window_2", "dual_t2"):
            assert case[name]["total_crashes"] == 0
    # dual_t2 ≈ window4 in reliable steady state (tiny difference only)
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_novelty_total"):
        assert abs(reli["dual_t2"][metric] - reli["trust_window"][metric]) < 0.01, metric
    assert reli["dual_t2"]["mean_self_soothes"] <= reli["trust_window"]["mean_self_soothes"] + 0.05
    # unreliable: dual ≈ window4; window2 is worse, not better
    for metric, tol in (("mean_low_energy_steps", 0.2), ("mean_high_fear_steps", 0.1),
                        ("mean_unmet_integral", 0.05), ("mean_novelty_total", 0.01)):
        assert abs(unrel["dual_t2"][metric] - unrel["trust_window"][metric]) < tol, metric
    assert unrel["window_2"]["mean_low_energy_steps"] > unrel["trust_window"]["mean_low_energy_steps"]
    assert unrel["window_2"]["mean_high_fear_steps"] > unrel["trust_window"]["mean_high_fear_steps"]
    assert unrel["window_2"]["mean_unmet_integral"] > unrel["trust_window"]["mean_unmet_integral"]
    # down: window2 actually better; dual sits close to window4
    assert down["window_2"]["mean_low_energy_steps"] < down["trust_window"]["mean_low_energy_steps"]
    assert down["window_2"]["mean_high_fear_steps"] < down["trust_window"]["mean_high_fear_steps"]
    assert down["window_2"]["mean_unmet_integral"] < down["trust_window"]["mean_unmet_integral"]
    assert down["window_2"]["mean_novelty_total"] > down["trust_window"]["mean_novelty_total"]
    assert abs(down["dual_t2"]["mean_low_energy_steps"] - down["trust_window"]["mean_low_energy_steps"]) < 0.2
    # up: dual ≈ window4; window2 does NOT beat window4 on fear/highF/unmet/lowE
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_novelty_total"):
        assert abs(up["dual_t2"][metric] - up["trust_window"][metric]) < 0.01, metric
    assert up["window_2"]["mean_fear"] > up["trust_window"]["mean_fear"]
    assert up["window_2"]["mean_low_energy_steps"] > up["trust_window"]["mean_low_energy_steps"]
    assert up["window_2"]["mean_high_fear_steps"] > up["trust_window"]["mean_high_fear_steps"]
    assert up["window_2"]["mean_unmet_integral"] > up["trust_window"]["mean_unmet_integral"]
    # only tiny novelty edge for window2 upward (not a general win)
    assert up["window_2"]["mean_novelty_total"] > up["trust_window"]["mean_novelty_total"]
    assert up["window_2"]["mean_novelty_total"] - up["trust_window"]["mean_novelty_total"] < 0.05
    print("fresh 100-seed secure-base dual/window2 limits test passed")


if __name__ == "__main__":
    test_fresh_100_seed_secure_base_reliable_unreliable_and_switch()
    test_secure_base_reproducibility()
    test_fresh_100_seed_dual_equals_window4_and_window2_does_not_win_up()
