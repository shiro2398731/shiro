"""Tests for isolated relief-efficiency learning toy (not live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.relief_efficiency_research import (  # noqa: E402
    ENV_HEAVY_EFFICIENT, ENV_HEAVY_EXPENSIVE, simulate_relief,
    staleness_weight_sweep, summarize_relief,
)


def test_env_a_learns_light_efficient_relief_and_saves_energy_with_tension_tradeoff():
    a_max = summarize_relief("max_relief", ENV_HEAVY_EXPENSIVE)
    a_learn = summarize_relief("learn", ENV_HEAVY_EXPENSIVE)
    assert a_learn["mean_light_uses"] > 50 and a_learn["mean_heavy_uses"] < 15
    assert a_learn["mean_eff_light"] > a_learn["mean_eff_heavy"]
    assert a_learn["total_crashes"] == 0 and a_max["total_crashes"] == 0
    assert a_learn["mean_low_energy_steps"] < a_max["mean_low_energy_steps"]
    assert a_learn["mean_energy"] > a_max["mean_energy"]
    # tradeoff: lighter actions are used more often and leave baseline tension
    # slightly higher, though still no high-tension/unmet steps in this toy
    assert a_learn["mean_reliefs"] > a_max["mean_reliefs"]
    assert a_learn["mean_tension"] > a_max["mean_tension"]
    assert a_learn["mean_high_tension_steps"] == 0 and a_learn["mean_unmet_integral"] == 0
    print("relief efficiency env A test passed")


def test_env_b_learns_heavy_efficient_and_matches_no_favorite_action():
    b_max = summarize_relief("max_relief", ENV_HEAVY_EFFICIENT)
    b_learn = summarize_relief("learn", ENV_HEAVY_EFFICIENT)
    a_learn = summarize_relief("learn", ENV_HEAVY_EXPENSIVE)
    assert b_learn["mean_heavy_uses"] > 50 and b_learn["mean_light_uses"] < 10
    assert b_learn["mean_eff_heavy"] > b_learn["mean_eff_light"]
    # not hardwired to light: A vs B choices reverse with environment
    assert a_learn["mean_light_uses"] > a_learn["mean_heavy_uses"]
    assert b_learn["mean_heavy_uses"] > b_learn["mean_light_uses"]
    assert b_learn["total_crashes"] == 0 and b_learn["mean_high_tension_steps"] == 0
    assert b_learn["mean_energy"] >= b_max["mean_energy"] - 0.01
    assert b_learn["mean_tension"] <= b_max["mean_tension"] + 0.06
    # same seed deterministic
    x = simulate_relief("learn", ENV_HEAVY_EXPENSIVE, seed=7).__dict__
    y = simulate_relief("learn", ENV_HEAVY_EXPENSIVE, seed=7).__dict__
    assert x == y
    print("relief efficiency env B / adaptiveness test passed")


def test_environment_reversals_plain_learn_and_surprise_reset_limits():
    ab_plain = summarize_relief("learn", ENV_HEAVY_EXPENSIVE,
                                env_after=ENV_HEAVY_EFFICIENT, switch_step=200)
    ba_plain = summarize_relief("learn", ENV_HEAVY_EFFICIENT,
                                env_after=ENV_HEAVY_EXPENSIVE, switch_step=200)
    # plain learner handles A->B ...
    assert ab_plain["mean_light_early"] > ab_plain["mean_heavy_early"]
    assert ab_plain["mean_heavy_late"] > ab_plain["mean_light_late"]
    assert ab_plain["mean_eff_heavy"] > ab_plain["mean_eff_light"]
    # ... but gets stuck on old heavy when B->A (rare exploration + slow EMA)
    assert ba_plain["mean_heavy_early"] > ba_plain["mean_light_early"]
    assert ba_plain["mean_heavy_late"] > ba_plain["mean_light_late"] * 5
    assert ba_plain["mean_eff_heavy"] > ba_plain["mean_eff_light"]
    # surprise-reset probes more after reversal but does NOT converge cleanly
    ab_reset = summarize_relief("learn_reset", ENV_HEAVY_EXPENSIVE,
                                env_after=ENV_HEAVY_EFFICIENT, switch_step=200)
    ba_reset = summarize_relief("learn_reset", ENV_HEAVY_EFFICIENT,
                                env_after=ENV_HEAVY_EXPENSIVE, switch_step=200)
    assert ab_reset["mean_light_late"] > 10 and ab_reset["mean_heavy_late"] > 10
    assert ba_reset["mean_light_late"] > 10
    assert ba_reset["mean_heavy_late"] > ba_reset["mean_light_late"]
    assert abs(ab_reset["mean_eff_heavy"] - 4.0) < 0.2
    assert abs(ab_reset["mean_eff_light"] - 4.0) < 0.2
    assert ab_reset["total_crashes"] == 0 and ba_reset["total_crashes"] == 0
    # no-switch static A/B: reset adds no false changes (identical to learn)
    a_reset = summarize_relief("learn_reset", ENV_HEAVY_EXPENSIVE)
    a_learn = summarize_relief("learn", ENV_HEAVY_EXPENSIVE)
    assert abs(a_reset["mean_heavy_uses"] - a_learn["mean_heavy_uses"]) < 0.01
    assert abs(a_reset["mean_light_uses"] - a_learn["mean_light_uses"]) < 0.01
    print("relief relearning limits test passed")


def test_window_learner_adapts_static_and_reversals_with_relearning_lag():
    kw = dict(explore_prob=0.12, window_k=3)
    a_static = summarize_relief("learn_window", ENV_HEAVY_EXPENSIVE, **kw)
    b_static = summarize_relief("learn_window", ENV_HEAVY_EFFICIENT, **kw)
    assert a_static["mean_light_uses"] > 70 and a_static["mean_eff_light"] > a_static["mean_eff_heavy"]
    assert b_static["mean_heavy_uses"] > 50 and b_static["mean_eff_heavy"] > b_static["mean_eff_light"]
    assert a_static["total_crashes"] == 0 and b_static["total_crashes"] == 0
    ab = summarize_relief("learn_window", ENV_HEAVY_EXPENSIVE,
                          env_after=ENV_HEAVY_EFFICIENT, switch_step=200, **kw)
    ba = summarize_relief("learn_window", ENV_HEAVY_EFFICIENT,
                          env_after=ENV_HEAVY_EXPENSIVE, switch_step=200, **kw)
    plain_ba = summarize_relief("learn", ENV_HEAVY_EFFICIENT,
                                env_after=ENV_HEAVY_EXPENSIVE, switch_step=200)
    # A->B: clean reversal to heavy; efficiency correct at end
    assert ab["mean_light_early"] > ab["mean_heavy_early"]
    assert ab["mean_heavy_late"] > 3 * ab["mean_light_late"]
    assert ab["mean_eff_heavy"] > ab["mean_eff_light"]
    assert ab["mean_energy"] >= 0.95 and ab["mean_low_energy_steps"] == 0
    # B->A: efficiency estimates eventually correct (plain learner stays wrong)
    assert ba["mean_eff_light"] > ba["mean_eff_heavy"]
    assert plain_ba["mean_eff_heavy"] > plain_ba["mean_eff_light"]
    assert ba["mean_light_late"] > plain_ba["mean_light_late"] * 5
    # still a lag: through the second half heavy usage remains > light;
    # tension also slightly higher than plain, while final energy is higher
    assert ba["mean_heavy_late"] > ba["mean_light_late"]
    assert ba["mean_energy"] >= plain_ba["mean_energy"]
    assert ba["mean_tension"] > plain_ba["mean_tension"]
    assert ba["total_crashes"] == 0 and ab["total_crashes"] == 0
    print("window learner static/reversal/lag test passed")


def test_staleness_bonus_learner_reverses_both_directions_with_small_tension_cost():
    kw = dict(explore_prob=0.12, window_k=3, staleness_weight=0.15)
    a_static = summarize_relief("learn_window_stale", ENV_HEAVY_EXPENSIVE, **kw)
    b_static = summarize_relief("learn_window_stale", ENV_HEAVY_EFFICIENT, **kw)
    ab = summarize_relief("learn_window_stale", ENV_HEAVY_EXPENSIVE,
                          env_after=ENV_HEAVY_EFFICIENT, switch_step=200, **kw)
    ba = summarize_relief("learn_window_stale", ENV_HEAVY_EFFICIENT,
                          env_after=ENV_HEAVY_EXPENSIVE, switch_step=200, **kw)
    plain_ba = summarize_relief("learn", ENV_HEAVY_EFFICIENT,
                                env_after=ENV_HEAVY_EXPENSIVE, switch_step=200)
    plain_ab = summarize_relief("learn", ENV_HEAVY_EXPENSIVE,
                                env_after=ENV_HEAVY_EFFICIENT, switch_step=200)
    # static preferences and efficiencies still correct
    assert a_static["mean_light_uses"] > 70 and a_static["mean_eff_light"] > a_static["mean_eff_heavy"]
    assert b_static["mean_heavy_uses"] > 50 and b_static["mean_eff_heavy"] > b_static["mean_eff_light"]
    # A->B clean reversal
    assert ab["mean_light_early"] > ab["mean_heavy_early"]
    assert ab["mean_heavy_late"] > 3 * ab["mean_light_late"]
    assert ab["mean_eff_heavy"] > ab["mean_eff_light"]
    assert ab["mean_low_energy_steps"] == 0 and ab["total_crashes"] == 0
    # B->A now reverses too, where plain learner stayed stuck
    assert plain_ba["mean_heavy_late"] > plain_ba["mean_light_late"] * 5
    assert ba["mean_heavy_early"] > ba["mean_light_early"]
    assert ba["mean_light_late"] > 3 * ba["mean_heavy_late"]
    assert ba["mean_eff_light"] > ba["mean_eff_heavy"]
    assert ba["mean_low_energy_steps"] <= 0.1 and ba["total_crashes"] == 0
    # tradeoff: more frequent light reliefs leave slightly higher final tension
    # than plain learner (but higher final energy)
    assert ba["mean_tension"] > plain_ba["mean_tension"]
    assert ba["mean_energy"] > plain_ba["mean_energy"]
    assert all(x["total_crashes"] == 0 for x in (a_static, b_static, ab, ba, plain_ab))
    print("staleness-bonus reversal test passed")


def test_repeated_reversals_tracked_across_four_blocks():
    schedule = [(100, ENV_HEAVY_EFFICIENT), (200, ENV_HEAVY_EXPENSIVE),
                (300, ENV_HEAVY_EFFICIENT)]
    kw = dict(explore_prob=0.12, window_k=3, staleness_weight=0.15,
              env_schedule=schedule)
    runs = [simulate_relief("learn_window_stale", ENV_HEAVY_EXPENSIVE, seed=i, **kw)
            for i in range(20)]

    def counts(lo, hi):
        h = sum(sum(1 for st, a in r.relief_log if lo <= st < hi and a == "heavy") for r in runs)
        l = sum(sum(1 for st, a in r.relief_log if lo <= st < hi and a == "light") for r in runs)
        return h, l

    h1, l1 = counts(0, 100)     # A: light efficient
    h2, l2 = counts(100, 200)   # B: heavy efficient
    h3, l3 = counts(200, 300)   # A again
    h4, l4 = counts(300, 400)   # B again
    assert l1 > 3 * h1
    assert h2 > 3 * l2
    assert l3 > h3                    # reverses back to light (less decisive)
    assert h4 > 3 * l4
    assert sum(r.crashes for r in runs) == 0
    assert sum(r.low_energy_steps for r in runs) == 0
    import statistics
    assert statistics.fmean(r.energy for r in runs) >= 0.95
    assert statistics.fmean(r.tension for r in runs) <= 0.25
    assert sum(r.eff_heavy for r in runs) / len(runs) > sum(r.eff_light for r in runs) / len(runs)
    print("repeated reversals test passed")


def test_staleness_weight_sensitivity_tradeoff_no_unique_optimum():
    weights = (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)
    sweep = staleness_weight_sweep(weights)
    light_late = [sweep[w]["B_to_A"]["mean_light_late"] for w in weights]
    heavy_late = [sweep[w]["B_to_A"]["mean_heavy_late"] for w in weights]
    # higher bonus speeds B->A reversal monotonically, with diminishing returns
    assert all(b > a for a, b in zip(light_late, light_late[1:]))
    assert all(b < a for a, b in zip(heavy_late, heavy_late[1:]))
    assert light_late[-1] > 2.2 * light_late[0]
    # A->B stays correct across weights; no crashes anywhere
    for w in weights:
        ab = sweep[w]["A_to_B"]
        sa = sweep[w]["static_A"]
        sb = sweep[w]["static_B"]
        assert ab["mean_heavy_late"] > 3 * ab["mean_light_late"]
        assert ab["mean_eff_heavy"] > ab["mean_eff_light"]
        assert ab["mean_low_energy_steps"] == 0
        assert sa["mean_light_uses"] > 70 and sb["mean_heavy_uses"] > 50
        assert all(sweep[w][k]["total_crashes"] == 0 for k in sweep[w])
    # static cost of more stale probes: slightly more heavy probes / tension in A
    a0 = sweep[weights[0]]["static_A"]
    a3 = sweep[weights[-1]]["static_A"]
    assert a3["mean_heavy_uses"] > a0["mean_heavy_uses"]
    assert a3["mean_tension"] > a0["mean_tension"]
    assert sweep[weights[-1]]["static_B"]["mean_low_energy_steps"] == sweep[weights[0]]["static_B"]["mean_low_energy_steps"]
    # mid weights .10-.20 are a reasonable plateau, not a unique optimum
    for w in (0.10, 0.15, 0.20):
        assert sweep[w]["B_to_A"]["mean_light_late"] > 25
        assert sweep[w]["B_to_A"]["mean_heavy_late"] < 10
    print("staleness weight sensitivity/tradeoff test passed")


if __name__ == "__main__":
    test_env_a_learns_light_efficient_relief_and_saves_energy_with_tension_tradeoff()
    test_env_b_learns_heavy_efficient_and_matches_no_favorite_action()
    test_environment_reversals_plain_learn_and_surprise_reset_limits()
    test_window_learner_adapts_static_and_reversals_with_relearning_lag()
    test_staleness_bonus_learner_reverses_both_directions_with_small_tension_cost()
    test_repeated_reversals_tracked_across_four_blocks()
    test_staleness_weight_sensitivity_tradeoff_no_unique_optimum()
