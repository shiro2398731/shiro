"""Tests for isolated secure-base care-seeking x exploration x fatigue toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.secure_base_exploration_research import (  # noqa: E402
    discount_trust_comparison, multi_window_policy_comparison, secure_base_policy_comparison,
    simulate_secure_base, summarize_secure_base, threat_frequency_sweep, window_size_case_sweep,
)


def _all(**kw):
    return {p: summarize_secure_base(p, **kw) for p in ("no_care", "always_seek", "trust_window")}


def test_reliable_care_releases_energy_and_exploration_secure_base_effect():
    r = _all(p_care=0.85)
    no, seek, trust = r["no_care"], r["always_seek"], r["trust_window"]
    assert no["total_crashes"] == 0 and trust["total_crashes"] == 0
    # secure base (toy): trust_window exploration/novelty > no_care, lower energy depletion/fear
    assert trust["mean_novelty_total"] > no["mean_novelty_total"]
    assert trust["mean_explores"] > no["mean_explores"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 5
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"] / 3
    assert trust["mean_unmet_integral"] < no["mean_unmet_integral"] / 5
    assert trust["mean_seeks"] > 10 and trust["mean_care_successes"] > 10
    # always seeking reliable care also frees energy/exploration
    assert seek["mean_novelty_total"] > no["mean_novelty_total"]
    assert seek["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 5
    print("secure-base reliable care test passed")


def test_unreliable_care_collapse_vs_adaptive_tradeoff():
    r = _all(p_care=0.15)
    no, seek, trust = r["no_care"], r["always_seek"], r["trust_window"]
    assert seek["total_crashes"] == 0  # toy benign; collapse is energy/fear/novelty not death
    assert seek["mean_low_energy_steps"] > 50 and seek["mean_high_fear_steps"] > 150
    assert seek["mean_novelty_total"] < no["mean_novelty_total"] - 5
    # trust_window avoids collapse; learns mostly self-soothing
    assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 10
    assert trust["mean_low_energy_steps"] < seek["mean_low_energy_steps"] * 0.75
    assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 5
    assert trust["mean_seeks"] < 10 and trust["mean_self_soothes"] > 40
    # but trust-learning still has a small overhead vs never relying on care
    assert trust["mean_low_energy_steps"] > no["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > no["mean_high_fear_steps"]
    assert trust["mean_novelty_total"] < no["mean_novelty_total"]
    print("secure-base unreliable care tradeoff test passed")


def test_switch_down_and_up_trust_window_vs_always_seek_and_no_care():
    down = _all(p_care=0.85, switch_to=0.15)
    up = _all(p_care=0.15, switch_to=0.85)
    for case in (down, up):
        no, seek, trust = case["no_care"], case["always_seek"], case["trust_window"]
        assert seek["mean_high_fear_steps"] > 80 and seek["mean_low_energy_steps"] > 20
        assert trust["mean_high_fear_steps"] < seek["mean_high_fear_steps"] / 8
        assert trust["mean_low_energy_steps"] < seek["mean_low_energy_steps"] * 1.3
        assert trust["mean_novelty_total"] > seek["mean_novelty_total"] + 3
        assert trust["mean_high_fear_steps"] < 20
    # down: early reliable care advantage survives after shift -> trust beats no_care
    assert down["trust_window"]["mean_low_energy_steps"] < down["no_care"]["mean_low_energy_steps"]
    assert down["trust_window"]["mean_high_fear_steps"] < down["no_care"]["mean_high_fear_steps"]
    assert down["trust_window"]["mean_novelty_total"] > down["no_care"]["mean_novelty_total"]
    # up: lingering early unreliable cost + not fully re-discovering care -> trust slightly behind no_care
    assert up["trust_window"]["mean_low_energy_steps"] > up["no_care"]["mean_low_energy_steps"]
    assert up["trust_window"]["mean_high_fear_steps"] > up["no_care"]["mean_high_fear_steps"]
    assert up["trust_window"]["mean_novelty_total"] < up["no_care"]["mean_novelty_total"]
    # reproducibility
    a = simulate_secure_base("trust_window", seed=17, steps=120, p_care=0.15, switch_to=0.85)
    b = simulate_secure_base("trust_window", seed=17, steps=120, p_care=0.15, switch_to=0.85)
    assert a == b
    print("secure-base switch/limits test passed")


def test_dual_t2_almost_degenerates_to_window4_and_window_size_tradeoff():
    c = secure_base_policy_comparison()
    for case_name, case in c.items():
        for name, d in case.items():
            assert d["total_crashes"] == 0, (case_name, name)
    reli, unrel = c["reliable"], c["unreliable"]
    down, up = c["down_85_to_15"], c["up_15_to_85"]
    # reliable: dual_t2 only marginally better than window4; window2 costs more
    w4, w2, d2 = reli["window_4"], reli["window_2"], reli["dual_t2"]
    assert abs(d2["mean_low_energy_steps"] - w4["mean_low_energy_steps"]) < 0.05
    assert d2["mean_novelty_total"] >= w4["mean_novelty_total"] - 0.01
    assert d2["mean_self_soothes"] <= w4["mean_self_soothes"] + 0.01
    assert w2["mean_low_energy_steps"] > w4["mean_low_energy_steps"] + 1
    assert w2["mean_novelty_total"] < w4["mean_novelty_total"]
    # unreliable/up: dual_t2 is numerically identical to window4; no magic recovery
    for case in (unrel, up):
        for metric in ("mean_fear", "mean_low_energy_steps", "mean_high_fear_steps",
                       "mean_unmet_integral", "mean_novelty_total", "mean_seeks"):
            assert abs(case["dual_t2"][metric] - case["window_4"][metric]) < 1e-9, metric
    # down: window4 slightly beats dual_t2; both beat no_care on low-energy/novelty
    dw4, dd2 = down["window_4"], down["dual_t2"]
    assert dw4["mean_low_energy_steps"] < dd2["mean_low_energy_steps"]
    assert dw4["mean_high_fear_steps"] < dd2["mean_high_fear_steps"]
    assert dw4["mean_unmet_integral"] < dd2["mean_unmet_integral"]
    assert dw4["mean_novelty_total"] > dd2["mean_novelty_total"]
    assert dd2["mean_low_energy_steps"] < down["no_care"]["mean_low_energy_steps"]
    assert dd2["mean_novelty_total"] > down["no_care"]["mean_novelty_total"]
    # up: tiny window helps exploration/energy vs window4, but hurts reliable steady state
    uw4, uw2 = up["window_4"], up["window_2"]
    assert uw2["mean_low_energy_steps"] < uw4["mean_low_energy_steps"]
    assert uw2["mean_unmet_integral"] < uw4["mean_unmet_integral"]
    assert uw2["mean_novelty_total"] > uw4["mean_novelty_total"]
    assert uw2["mean_care_successes"] > uw4["mean_care_successes"]
    # reproducibility
    a = simulate_secure_base("trust_dual", seed=9, steps=120, p_care=0.85)
    b = simulate_secure_base("trust_dual", seed=9, steps=120, p_care=0.85)
    assert a == b
    print("secure-base dual_t2/window-size tradeoff test passed")


def test_threat_frequency_boundary_floor_mid_and_high_harness_cost():
    sw = threat_frequency_sweep()
    for pt, row in sw.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (pt, name)
    # low threat .03: floor effect, all policies similar and tiny care effect
    low = sw[0.03]
    assert low["no_care"]["mean_low_energy_steps"] < 5 and low["no_care"]["mean_high_fear_steps"] < 1
    assert low["trust_window"]["mean_low_energy_steps"] < 5 and low["trust_window"]["mean_high_fear_steps"] < 1
    nv = [low[p]["mean_novelty_total"] for p in ("no_care", "always_seek", "trust_window")]
    assert max(nv) - min(nv) < 0.1
    # moderate .08: secure-base benefit strong
    mid = sw[0.08]
    assert mid["trust_window"]["mean_novelty_total"] > mid["no_care"]["mean_novelty_total"] + 0.3
    assert mid["trust_window"]["mean_low_energy_steps"] < mid["no_care"]["mean_low_energy_steps"] / 5
    assert mid["trust_window"]["mean_high_fear_steps"] < mid["no_care"]["mean_high_fear_steps"] / 3
    # high threat .15: no_care collapses; always-seek oracle best;
    # trust_window much better than no_care but pays rising noise/self-soothe cost
    high = sw[0.15]
    no, seek, trust = high["no_care"], high["always_seek"], high["trust_window"]
    assert no["mean_low_energy_steps"] > 100 and no["mean_high_fear_steps"] > 50
    assert no["mean_unmet_integral"] > 40 and no["mean_novelty_total"] < 10
    assert seek["mean_low_energy_steps"] < 5 and seek["mean_high_fear_steps"] < 5
    assert seek["mean_novelty_total"] > 13.5
    assert trust["mean_low_energy_steps"] > 3 * seek["mean_low_energy_steps"]
    assert trust["mean_high_fear_steps"] > 2 * seek["mean_high_fear_steps"]
    assert trust["mean_novelty_total"] < seek["mean_novelty_total"]
    assert trust["mean_low_energy_steps"] < no["mean_low_energy_steps"] / 4
    assert trust["mean_high_fear_steps"] < no["mean_high_fear_steps"] / 4
    assert trust["mean_novelty_total"] > no["mean_novelty_total"] + 5
    assert trust["mean_self_soothes"] > 10
    # reproducibility
    a = simulate_secure_base("trust_window", seed=3, steps=150, p_care=0.85, p_threat=0.15)
    b = simulate_secure_base("trust_window", seed=3, steps=150, p_care=0.85, p_threat=0.15)
    assert a == b
    print("secure-base threat-frequency boundary test passed")


def test_window_size_tradeoff_large_wins_steady_high_threat_k4_down_k2_up():
    sw = window_size_case_sweep()
    ks = (2, 4, 8, 12)
    for k in ks:
        for case, d in sw[k].items():
            assert d["total_crashes"] == 0, (k, case)
    mid = sw[12]["reliable_mid"]; mid4 = sw[4]["reliable_mid"]
    # stable reliable moderate: K12 slightly better than K4 on most metrics
    assert mid["mean_low_energy_steps"] < mid4["mean_low_energy_steps"]
    assert mid["mean_high_fear_steps"] < mid4["mean_high_fear_steps"]
    assert mid["mean_unmet_integral"] < mid4["mean_unmet_integral"]
    assert mid["mean_novelty_total"] > mid4["mean_novelty_total"]
    assert sw[2]["reliable_mid"]["mean_low_energy_steps"] > mid4["mean_low_energy_steps"]
    # high threat reliable: larger window monotonically improves all key metrics
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral"):
        vals = [sw[k]["reliable_high"][metric] for k in ks]
        assert all(b < a for a, b in zip(vals, vals[1:])), (metric, vals)
    nv = [sw[k]["reliable_high"]["mean_novelty_total"] for k in ks]
    assert all(b > a for a, b in zip(nv, nv[1:])), nv
    high12 = sw[12]["reliable_high"]
    assert high12["mean_low_energy_steps"] < 8 and high12["mean_high_fear_steps"] < 5
    assert high12["mean_self_soothes"] < 5 and high12["mean_novelty_total"] > 13.7
    # ... but still not an oracle: always-seek remains better under high threat
    oracle = summarize_secure_base("always_seek", p_care=0.85, p_threat=0.15)
    assert high12["mean_low_energy_steps"] > oracle["mean_low_energy_steps"]
    assert high12["mean_high_fear_steps"] > oracle["mean_high_fear_steps"]
    assert high12["mean_unmet_integral"] > oracle["mean_unmet_integral"]
    assert high12["mean_novelty_total"] < oracle["mean_novelty_total"]
    # down-shift: K4 adapts best; large windows lag badly
    down = sw[4]["down_85_to_15"]
    for k in (8, 12):
        assert down["mean_low_energy_steps"] < sw[k]["down_85_to_15"]["mean_low_energy_steps"]
        assert down["mean_high_fear_steps"] < sw[k]["down_85_to_15"]["mean_high_fear_steps"]
        assert down["mean_unmet_integral"] < sw[k]["down_85_to_15"]["mean_unmet_integral"]
        assert down["mean_novelty_total"] > sw[k]["down_85_to_15"]["mean_novelty_total"]
    assert down["mean_low_energy_steps"] < sw[2]["down_85_to_15"]["mean_low_energy_steps"]
    # up-shift: K2 best among windows; K4/K8/K12 closer but weaker on energy/unmet/novelty
    up2 = sw[2]["up_15_to_85"]
    for k in (4, 8, 12):
        assert up2["mean_low_energy_steps"] < sw[k]["up_15_to_85"]["mean_low_energy_steps"]
        assert up2["mean_unmet_integral"] < sw[k]["up_15_to_85"]["mean_unmet_integral"]
        assert up2["mean_novelty_total"] > sw[k]["up_15_to_85"]["mean_novelty_total"]
    # unreliable mid: large windows slightly reduce low-energy/high-fear vs K4, no novelty gain
    un4, un8 = sw[4]["unreliable_mid"], sw[8]["unreliable_mid"]
    assert un8["mean_low_energy_steps"] < un4["mean_low_energy_steps"]
    assert un8["mean_high_fear_steps"] < un4["mean_high_fear_steps"]
    assert abs(un8["mean_novelty_total"] - un4["mean_novelty_total"]) < 0.02
    print("secure-base window-size tradeoff test passed")


def test_dual_window_two_failure_override_too_jumpy_and_not_a_solution():
    c = multi_window_policy_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # stable reliable moderate: dual_window is substantially worse than both fixed windows
    mid = c["reliable_mid"]
    for m in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_self_soothes"):
        assert mid["dual_window"][m] > mid["window_4"][m] > mid["window_12"][m], m
    assert mid["dual_window"]["mean_novelty_total"] < mid["window_4"]["mean_novelty_total"]
    # high threat: dual_window becomes as jumpy as tiny windows, losing large-window benefit
    high = c["reliable_high"]
    for m in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_self_soothes"):
        assert high["dual_window"][m] > high["window_4"][m] > high["window_12"][m], m
    assert high["dual_window"]["mean_low_energy_steps"] > 30
    assert high["dual_window"]["mean_high_fear_steps"] > 20
    assert high["dual_window"]["mean_novelty_total"] < high["window_4"]["mean_novelty_total"]
    # unreliable: also slightly worse
    un = c["unreliable_mid"]
    assert un["dual_window"]["mean_low_energy_steps"] > un["window_4"]["mean_low_energy_steps"]
    assert un["dual_window"]["mean_high_fear_steps"] > un["window_4"]["mean_high_fear_steps"]
    assert un["dual_window"]["mean_unmet_integral"] > un["window_4"]["mean_unmet_integral"]
    # down: mixed—better high-fear/unmet but more low-energy and slightly more self-soothing
    down = c["down_85_to_15"]
    assert down["dual_window"]["mean_low_energy_steps"] > down["window_4"]["mean_low_energy_steps"]
    assert down["dual_window"]["mean_high_fear_steps"] < down["window_4"]["mean_high_fear_steps"]
    assert down["dual_window"]["mean_unmet_integral"] < down["window_4"]["mean_unmet_integral"]
    # up: tiny edge in unmet/novelty/energy, but more lowE/highF and still far from window2's gains
    up = c["up_15_to_85"]
    assert up["dual_window"]["mean_unmet_integral"] < up["window_4"]["mean_unmet_integral"]
    assert up["dual_window"]["mean_novelty_total"] > up["window_4"]["mean_novelty_total"]
    assert up["dual_window"]["mean_energy"] > up["window_4"]["mean_energy"]
    assert up["dual_window"]["mean_low_energy_steps"] > up["window_4"]["mean_low_energy_steps"]
    assert up["dual_window"]["mean_high_fear_steps"] > up["window_4"]["mean_high_fear_steps"]
    assert up["dual_window"]["mean_low_energy_steps"] > 31.3 + 2  # window2's up lowE ~31.3
    # reproducibility
    a = simulate_secure_base("trust_dual_window", seed=3, steps=150, p_care=0.85, p_threat=0.15, window_k=12)
    b = simulate_secure_base("trust_dual_window", seed=3, steps=150, p_care=0.85, p_threat=0.15, window_k=12)
    assert a == b
    print("secure-base dual-window negative tradeoff test passed")


def test_discount_beta_trust_mixed_gains_not_full_solution():
    c = discount_trust_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # reliable moderate: gamma .95 beats window4 and approaches window12
    mid = c["reliable_mid"]
    d95, k4, k12, d90 = mid["discount_95"], mid["window_4"], mid["window_12"], mid["discount_90"]
    assert d95["mean_low_energy_steps"] < k4["mean_low_energy_steps"]
    assert d95["mean_high_fear_steps"] < k4["mean_high_fear_steps"]
    assert d95["mean_unmet_integral"] < k4["mean_unmet_integral"]
    assert d95["mean_self_soothes"] < k4["mean_self_soothes"]
    assert d95["mean_low_energy_steps"] > k12["mean_low_energy_steps"]  # not as calm as K12
    assert d90["mean_low_energy_steps"] > d95["mean_low_energy_steps"]
    # reliable high threat: discount .90 beats window4, but gamma .95 is noisier and both lag K12
    high = c["reliable_high"]
    d90h, d95h, k4h, k12h = high["discount_90"], high["discount_95"], high["window_4"], high["window_12"]
    for m in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral", "mean_self_soothes"):
        assert d90h[m] < k4h[m], m
    assert d90h["mean_novelty_total"] > k4h["mean_novelty_total"]
    assert d90h["mean_low_energy_steps"] < d95h["mean_low_energy_steps"]
    assert d90h["mean_high_fear_steps"] < d95h["mean_high_fear_steps"]
    assert d90h["mean_low_energy_steps"] > k12h["mean_low_energy_steps"]
    assert d90h["mean_high_fear_steps"] > k12h["mean_high_fear_steps"]
    # unreliable: mixed versus window4
    un = c["unreliable_mid"]
    assert un["discount_90"]["mean_low_energy_steps"] > un["window_4"]["mean_low_energy_steps"]
    assert un["discount_90"]["mean_high_fear_steps"] < un["window_4"]["mean_high_fear_steps"]
    assert un["discount_90"]["mean_unmet_integral"] < un["window_4"]["mean_unmet_integral"]
    assert un["discount_90"]["mean_novelty_total"] < un["window_4"]["mean_novelty_total"]
    # down-switch: much slower than window4 (worse on all four), only partial edge over K12
    down = c["down_85_to_15"]
    for m in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral"):
        assert down["discount_90"][m] > down["window_4"][m], m
    assert down["discount_90"]["mean_novelty_total"] < down["window_4"]["mean_novelty_total"]
    assert down["discount_90"]["mean_high_fear_steps"] < down["window_12"]["mean_high_fear_steps"]
    assert down["discount_90"]["mean_unmet_integral"] < down["window_12"]["mean_unmet_integral"]
    # up-switch: mixed—higher-fear/unmet/novelty better, low-energy/energy worse than window4
    up = c["up_15_to_85"]
    assert up["discount_90"]["mean_high_fear_steps"] < up["window_4"]["mean_high_fear_steps"]
    assert up["discount_90"]["mean_unmet_integral"] < up["window_4"]["mean_unmet_integral"]
    assert up["discount_90"]["mean_novelty_total"] > up["window_4"]["mean_novelty_total"]
    assert up["discount_90"]["mean_low_energy_steps"] > up["window_4"]["mean_low_energy_steps"]
    assert up["discount_90"]["mean_energy"] < up["window_4"]["mean_energy"]
    # reproducibility
    a = simulate_secure_base("trust_discount", seed=13, steps=150, p_care=0.85, p_threat=0.15, trust_discount=0.90)
    b = simulate_secure_base("trust_discount", seed=13, steps=150, p_care=0.85, p_threat=0.15, trust_discount=0.90)
    assert a == b
    print("secure-base discount-Beta mixed tradeoff test passed")


if __name__ == "__main__":
    test_reliable_care_releases_energy_and_exploration_secure_base_effect()
    test_unreliable_care_collapse_vs_adaptive_tradeoff()
    test_switch_down_and_up_trust_window_vs_always_seek_and_no_care()
    test_dual_t2_almost_degenerates_to_window4_and_window_size_tradeoff()
    test_threat_frequency_boundary_floor_mid_and_high_harness_cost()
    test_window_size_tradeoff_large_wins_steady_high_threat_k4_down_k2_up()
    test_dual_window_two_failure_override_too_jumpy_and_not_a_solution()
    test_discount_beta_trust_mixed_gains_not_full_solution()
