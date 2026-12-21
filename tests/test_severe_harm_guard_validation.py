"""Tests for fresh 100-seed post-harm guard validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_harm_guard_validation import run_harm_guard_validation  # noqa: E402
from src.L5_cognition.grounded_action_research import simulate_grounded_loop  # noqa: E402


def test_fresh_100_seed_harm_guard_fear70_roles_and_combination():
    c = run_harm_guard_validation()["configs"]["0.7"]
    for guards in c.values():
        for d in guards.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    n0, nh, nc = c["nocare"]["none"], c["nocare"]["postharm30"], c["nocare"]["postcare30"]
    assert nh["mean_harms"] < n0["mean_harms"] - 3 and abs(nh["mean_high_fear_steps"] - n0["mean_high_fear_steps"]) < 0.6
    assert nh["mean_novelty"] > n0["mean_novelty"] and nh["mean_rests"] > n0["mean_rests"] + 80
    assert nh["mean_explores"] < n0["mean_explores"] - 7 and nh["mean_safe_probes"] > n0["mean_safe_probes"] + 15
    assert nc == n0  # no care -> post-care window never triggers
    h0, hh, hc, hb = (c["hard"][k] for k in ("none", "postharm30", "postcare30", "both30"))
    g0, gh, gc, gb = (c["g3"][k] for k in ("none", "postharm30", "postcare30", "both30"))
    assert hh["mean_harms"] < h0["mean_harms"] - 5 and gh["mean_harms"] < g0["mean_harms"] - 5
    assert hc["mean_high_fear_steps"] < hh["mean_high_fear_steps"] - 0.4
    assert gc["mean_high_fear_steps"] < gh["mean_high_fear_steps"] - 0.4
    assert hb["mean_harms"] < hh["mean_harms"] and hb["mean_harms"] < hc["mean_harms"]
    assert hb["mean_high_fear_steps"] < hh["mean_high_fear_steps"] and abs(hb["mean_high_fear_steps"] - hc["mean_high_fear_steps"]) < 0.05
    assert hb["mean_novelty"] > hc["mean_novelty"] and hb["mean_novelty"] > hh["mean_novelty"]
    assert hb["mean_rests"] > hh["mean_rests"] and hb["mean_explores"] < hh["mean_explores"]
    assert gb["mean_harms"] < gh["mean_harms"] and gb["mean_harms"] < gc["mean_harms"]
    assert gb["mean_high_fear_steps"] < gh["mean_high_fear_steps"] and abs(gb["mean_high_fear_steps"] - gc["mean_high_fear_steps"]) < 0.05
    assert gb["mean_novelty"] > gc["mean_novelty"] and gb["mean_novelty"] > gh["mean_novelty"]
    assert gb["mean_rests"] > gh["mean_rests"] and gb["mean_explores"] < gh["mean_explores"]
    assert hb["mean_cares"] < hh["mean_cares"] < h0["mean_cares"]
    assert hb["mean_harms"] < n0["mean_harms"] and gb["mean_harms"] < n0["mean_harms"]
    assert hb["mean_high_fear_steps"] < 0.5 and gb["mean_high_fear_steps"] < 1.2
    assert hb["mean_novelty"] > n0["mean_novelty"] and gb["mean_novelty"] > n0["mean_novelty"]
    assert hb["mean_rests"] > n0["mean_rests"] + 100 and gb["mean_rests"] > n0["mean_rests"] + 100
    assert hb["mean_explores"] < n0["mean_explores"] - 7
    print("fresh 100-seed harm guard F.70 test passed")


def test_fresh_100_seed_harm_guard_fear10_care_window_almost_no_gain():
    c = run_harm_guard_validation()["configs"]["0.1"]
    for guards in c.values():
        for d in guards.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    n0, nh = c["nocare"]["none"], c["nocare"]["postharm30"]
    assert nh["mean_harms"] < n0["mean_harms"] - 3 and nh["mean_novelty"] > n0["mean_novelty"]
    assert nh["mean_high_fear_steps"] <= n0["mean_high_fear_steps"] + 0.02
    assert nh["mean_rests"] > n0["mean_rests"] + 80 and nh["mean_explores"] < n0["mean_explores"] - 7
    assert c["nocare"]["postcare30"] == n0
    hh, hb, hc = (c["hard"][k] for k in ("postharm30", "both30", "postcare30"))
    gh, gb, gc = (c["g3"][k] for k in ("postharm30", "both30", "postcare30"))
    assert hh["mean_harms"] < c["hard"]["none"]["mean_harms"] - 5
    assert hb["mean_harms"] < hh["mean_harms"] + 0.1 and abs(hb["mean_rests"] - hh["mean_rests"]) < 3
    assert hh["mean_high_fear_steps"] < 0.05 and hc["mean_high_fear_steps"] > 0.15
    assert gh["mean_high_fear_steps"] < 0.05 and gc["mean_high_fear_steps"] > 0.15
    assert gb["mean_harms"] < gh["mean_harms"] + 0.1 and gb["mean_high_fear_steps"] < 0.05
    assert hb["mean_novelty"] > hc["mean_novelty"]
    print("fresh 100-seed harm guard F.10 test passed")


def test_harm_guard_validation_reproducible():
    kw = dict(seed=1007, steps=150, initial_fear=0.70, p_harm=0.45, initial_care_available=0.80,
              care_mode="severe_graded", post_care_protect_steps=30, post_harm_protect_steps=30)
    assert simulate_grounded_loop(**kw) == simulate_grounded_loop(**kw)
    print("harm guard validation reproducibility test passed")


if __name__ == "__main__":
    test_fresh_100_seed_harm_guard_fear70_roles_and_combination()
    test_fresh_100_seed_harm_guard_fear10_care_window_almost_no_gain()
    test_harm_guard_validation_reproducible()
