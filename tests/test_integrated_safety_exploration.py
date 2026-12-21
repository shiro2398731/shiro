"""Tests for isolated integrated fatigue/satiety x safety exploration toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import (  # noqa: E402
    adaptive_caution_comparison, caution_decay_sweep, caution_recovery_comparison,
    danger_switch_comparison, growing_caution_comparison, mix_need_probe_sweep,
    mix_probe_sweep, pure_curiosity_boundary_comparison, pure_curiosity_probe_sweep, simulate_safety_exploration,
    safe_value_comparison, safe_value_switch_comparison, summarize_safety_exploration,
    value_aware_danger_robustness,
)


def test_moderate_danger_integrated_triple_gate_dominates_single_gates():
    a = summarize_safety_exploration("always_risky")
    f = summarize_safety_exploration("fatigue_only")
    s = summarize_safety_exploration("safety_only")
    i = summarize_safety_exploration("integrated")
    assert i["total_crashes"] == 0
    assert a["total_crashes"] > 0 and s["total_crashes"] > 0
    assert i["mean_harms"] < f["mean_harms"] and i["mean_harms"] < a["mean_harms"]
    assert i["mean_high_fear_steps"] < s["mean_high_fear_steps"]
    assert i["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 2
    assert i["mean_low_energy_steps"] < a["mean_low_energy_steps"]
    assert i["mean_low_energy_steps"] < s["mean_low_energy_steps"]
    assert i["mean_unmet_integral"] < s["mean_unmet_integral"] and i["mean_unmet_integral"] < a["mean_unmet_integral"]
    # no novelty collapse: integrated novelty at least as high as baselines (toy ceiling)
    assert i["mean_novelty_total"] >= a["mean_novelty_total"] - 0.1
    print("integrated safety exploration moderate-danger test passed")


def test_dangerous_and_safe_regimes_tradeoffs_hold():
    for ph in (0.70, 0.20):
        a = summarize_safety_exploration("always_risky", p_harm=ph)
        f = summarize_safety_exploration("fatigue_only", p_harm=ph)
        s = summarize_safety_exploration("safety_only", p_harm=ph)
        i = summarize_safety_exploration("integrated", p_harm=ph)
        assert i["total_crashes"] == 0
        assert a["total_crashes"] > 0 and s["total_crashes"] > 0
        assert i["mean_low_energy_steps"] < a["mean_low_energy_steps"]
        assert i["mean_low_energy_steps"] <= min(f["mean_low_energy_steps"], s["mean_low_energy_steps"]) + 0.05
        assert i["mean_high_fear_steps"] < f["mean_high_fear_steps"]
        assert i["mean_harms"] < f["mean_harms"]
        if ph >= 0.70:
            assert i["mean_high_fear_steps"] < a["mean_high_fear_steps"] / 2
            assert i["mean_risky_explores"] < a["mean_risky_explores"]
    print("integrated safety exploration danger/safe regimes test passed")


def test_random_seed_reproducible_and_numeric_only():
    s1 = simulate_safety_exploration("integrated", seed=11, steps=120)
    s2 = simulate_safety_exploration("integrated", seed=11, steps=120)
    assert s1 == s2
    print("integrated safety exploration reproducibility test passed")


def test_adaptive_caution_gate_reduces_harm_high_fear_unmet_at_small_low_danger_novelty_cost():
    c = adaptive_caution_comparison()
    for ph, row in c.items():
        fixed, adapt = row["integrated"], row["adaptive_gate"]
        assert fixed["total_crashes"] == 0 and adapt["total_crashes"] == 0, ph
        assert adapt["mean_high_fear_steps"] < 1.0, ph
        assert adapt["mean_high_fear_steps"] < fixed["mean_high_fear_steps"] / 5, ph
        assert adapt["mean_harms"] < fixed["mean_harms"], ph
        assert adapt["mean_low_energy_steps"] <= fixed["mean_low_energy_steps"] + 0.05, ph
        assert adapt["mean_unmet_integral"] < fixed["mean_unmet_integral"], ph
        assert adapt["mean_risky_explores"] < fixed["mean_risky_explores"], ph
        assert adapt["mean_safe_explores"] > fixed["mean_safe_explores"] + 10, ph
        assert adapt["mean_novelty_total"] > fixed["mean_novelty_total"] - 0.5, ph
    # at high danger adaptive caution gives MORE novelty, not less
    assert c["0.7"]["adaptive_gate"]["mean_novelty_total"] > c["0.7"]["integrated"]["mean_novelty_total"]
    # at low danger a small novelty cost is paid for the large safety/unmet gain
    assert c["0.2"]["adaptive_gate"]["mean_novelty_total"] < c["0.2"]["integrated"]["mean_novelty_total"]
    # reproducible
    a = simulate_safety_exploration("adaptive_gate", seed=7, steps=120, p_harm=0.45)
    b = simulate_safety_exploration("adaptive_gate", seed=7, steps=120, p_harm=0.45)
    assert a == b
    print("adaptive caution gate tradeoff test passed")


def test_caution_danger_switches_sticky_but_safe_alternative_limits_novelty_cost():
    c = danger_switch_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # high -> low: adaptive protects well, but final caution stays elevated (~.4),
    # and late novelty is slightly below fixed; full-run novelty is still fine/higher
    hl = c["high_to_low"]
    f, a = hl["integrated"], hl["adaptive_gate"]
    assert a["mean_late_high_fear_steps"] < 1 and a["mean_late_high_fear_steps"] < f["mean_late_high_fear_steps"] / 4
    assert a["mean_late_harms"] < f["mean_late_harms"]
    assert a["mean_late_safe_explores"] > f["mean_late_safe_explores"] + 5
    assert a["mean_late_risky_explores"] < f["mean_late_risky_explores"]
    assert a["mean_late_novelty_total"] < f["mean_late_novelty_total"]
    assert f["mean_late_novelty_total"] - a["mean_late_novelty_total"] < 0.5
    assert a["mean_novelty_total"] >= f["mean_novelty_total"] - 0.1
    assert a["mean_caution"] > 0.2  # sticky, not reset by low-danger environment
    # low -> high: adaptive raises caution quickly, protects late, novelty not reduced
    lh = c["low_to_high"]
    f, a = lh["integrated"], lh["adaptive_gate"]
    assert a["mean_late_high_fear_steps"] < f["mean_late_high_fear_steps"] / 10
    assert a["mean_late_harms"] < f["mean_late_harms"]
    assert a["mean_late_safe_explores"] > f["mean_late_safe_explores"] + 5
    assert a["mean_late_novelty_total"] > f["mean_late_novelty_total"]
    assert a["mean_novelty_total"] > f["mean_novelty_total"]
    assert a["mean_caution"] > 0.3
    # stable low/high: adaptive caution stays harm-driven nonzero in both (no decay back to zero)
    assert c["stable_low"]["adaptive_gate"]["mean_caution"] > 0.3
    assert c["stable_high"]["adaptive_gate"]["mean_caution"] > 0.4
    assert c["stable_low"]["integrated"]["mean_caution"] == 0.0
    # reproducibility
    a1 = simulate_safety_exploration("adaptive_gate", seed=9, steps=200, p_harm=0.70, p_harm_after=0.20)
    a2 = simulate_safety_exploration("adaptive_gate", seed=9, steps=200, p_harm=0.70, p_harm_after=0.20)
    assert a1 == a2
    print("caution danger-switch sticky-but-safe tradeoff test passed")


def test_safe_period_caution_decay_recovers_low_danger_without_losing_protection():
    c = caution_recovery_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # stable low: recovers caution and novelty, keeps most protection
    low = c["stable_low"]
    f, a, r = low["integrated"], low["adaptive_gate"], low["adaptive_recover"]
    assert r["mean_caution"] < a["mean_caution"] / 2
    assert r["mean_novelty_total"] > a["mean_novelty_total"]
    assert r["mean_novelty_total"] <= f["mean_novelty_total"] + 0.05
    assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    assert r["mean_harms"] < f["mean_harms"]
    assert r["mean_unmet_integral"] < f["mean_unmet_integral"] / 5
    # some safety margin is traded vs no-decay adaptive (harms slightly higher)
    assert r["mean_harms"] > a["mean_harms"]
    # stable mid/high: retains most protection while caution is a little lower
    for case_name, fixed_ratio in (("stable_mid", 10), ("stable_high", 10)):
        row = c[case_name]
        f, a, r = row["integrated"], row["adaptive_gate"], row["adaptive_recover"]
        assert r["mean_caution"] < a["mean_caution"]
        assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / fixed_ratio
        assert r["mean_harms"] < f["mean_harms"]
        assert r["mean_novelty_total"] > f["mean_novelty_total"]
        assert r["mean_harms"] > a["mean_harms"]  # small protection cost vs no-decay
    assert c["stable_high"]["adaptive_recover"]["mean_high_fear_steps"] < 2.0
    # high -> low: late novelty recovers near fixed, final caution much lower,
    # while late harms remain below fixed and late high-fear stays low
    hl = c["high_to_low"]
    f, a, r = hl["integrated"], hl["adaptive_gate"], hl["adaptive_recover"]
    assert r["mean_late_novelty_total"] > a["mean_late_novelty_total"]
    assert r["mean_late_novelty_total"] >= f["mean_late_novelty_total"] - 0.05
    assert r["mean_caution"] < a["mean_caution"] / 1.5
    assert r["mean_caution"] > 0.05
    assert r["mean_late_high_fear_steps"] < 1
    assert r["mean_late_harms"] < f["mean_late_harms"]
    assert r["mean_late_risky_explores"] > a["mean_late_risky_explores"]
    assert r["mean_novelty_total"] > a["mean_novelty_total"]
    # low -> high: still protects quickly, never loses caution, novelty >= fixed
    lh = c["low_to_high"]
    f, a, r = lh["integrated"], lh["adaptive_gate"], lh["adaptive_recover"]
    assert r["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert r["mean_late_high_fear_steps"] < 1
    assert r["mean_late_harms"] < f["mean_late_harms"]
    assert r["mean_caution"] > 0.3
    assert r["mean_novelty_total"] > f["mean_novelty_total"]
    assert r["mean_harms"] > a["mean_harms"]  # slight protection cost vs no-decay
    # too-fast decay .01 loses protection in stable high threat
    fast = summarize_safety_exploration("adaptive_gate_recover", p_harm=0.70,
                                        p_harm_after=0.70, caution_safe_decay=0.01)
    assert fast["mean_high_fear_steps"] > 20 and fast["mean_caution"] < 0.2
    # reproducibility
    s1 = simulate_safety_exploration("adaptive_gate_recover", seed=5, steps=150,
                                     p_harm=0.70, p_harm_after=0.20, caution_safe_decay=0.003)
    s2 = simulate_safety_exploration("adaptive_gate_recover", seed=5, steps=150,
                                     p_harm=0.70, p_harm_after=0.20, caution_safe_decay=0.003)
    assert s1 == s2
    print("caution safe-period decay recovery test passed")


def test_caution_decay_sweep_smooth_tradeoff_and_cliff_no_unique_optimum():
    sw = caution_decay_sweep()
    decs = (0.0, 0.001, 0.002, 0.003, 0.005, 0.01)
    for dec in decs:
        for case, d in sw[dec].items():
            assert d["total_crashes"] == 0, (dec, case)
    # caution drops monotonically with decay in every case
    for case in ("stable_low", "stable_high", "high_to_low", "low_to_high"):
        vals = [sw[d][case]["mean_caution"] for d in decs]
        assert all(b < a for a, b in zip(vals, vals[1:])), (case, vals)
    # stable high: high-fear/harms rise with decay; novelty peaks at .001, .01 is a cliff
    for metric in ("mean_high_fear_steps", "mean_harms", "mean_unmet_integral"):
        vals = [sw[d]["stable_high"][metric] for d in decs[1:]]
        assert all(b > a for a, b in zip(vals, vals[1:])), (metric, vals)
    nv = {d: sw[d]["stable_high"]["mean_novelty_total"] for d in decs[1:]}
    assert nv[0.001] == max(nv.values())
    assert nv[0.003] > nv[0.005] > nv[0.01]
    assert sw[0.001]["stable_high"]["mean_high_fear_steps"] < sw[0.003]["stable_high"]["mean_high_fear_steps"]
    assert sw[0.01]["stable_high"]["mean_high_fear_steps"] > 50
    assert sw[0.005]["stable_high"]["mean_high_fear_steps"] < 2
    # stable low: .003 recovers more novelty than .002/.001 and remains safer than .005/.01
    assert sw[0.003]["stable_low"]["mean_novelty_total"] > sw[0.002]["stable_low"]["mean_novelty_total"]
    assert sw[0.003]["stable_low"]["mean_novelty_total"] > sw[0.001]["stable_low"]["mean_novelty_total"]
    assert sw[0.003]["stable_low"]["mean_novelty_total"] > sw[0.005]["stable_low"]["mean_novelty_total"]
    assert sw[0.003]["stable_low"]["mean_caution"] < sw[0.001]["stable_low"]["mean_caution"]
    # high->low: late novelty rises with decay, but high-fear/harms also rise; .01 cliff
    for metric in ("mean_high_fear_steps", "mean_harms", "mean_unmet_integral", "mean_late_novelty_total"):
        vals = [sw[d]["high_to_low"][metric] for d in decs[1:]]
        assert all(b > a for a, b in zip(vals, vals[1:])), (metric, vals)
    assert sw[0.01]["high_to_low"]["mean_high_fear_steps"] > 20
    assert sw[0.003]["high_to_low"]["mean_high_fear_steps"] < 2
    # low->high: protection erodes at high decay, especially .01
    vals = [sw[d]["low_to_high"]["mean_high_fear_steps"] for d in decs[1:]]
    assert all(b >= a for a, b in zip(vals, vals[1:])), vals
    assert sw[0.01]["low_to_high"]["mean_high_fear_steps"] > 15
    assert sw[0.003]["low_to_high"]["mean_high_fear_steps"] < 0.5
    print("caution decay sweep tradeoff/cliff test passed")


def test_growing_decay_approaches_fixed_low_danger_and_respects_protection_tradeoffs():
    c = growing_caution_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # stable low: growing_A better novelty/protection than fixed-.003 decay, calmer than no-decay
    low = c["stable_low"]
    f, a, r, g, gb = (low[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A", "growing_B"))
    assert g["mean_novelty_total"] > r["mean_novelty_total"] and g["mean_novelty_total"] > a["mean_novelty_total"]
    assert g["mean_novelty_total"] <= f["mean_novelty_total"] + 0.05
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"]
    assert g["mean_caution"] < a["mean_caution"] and g["mean_caution"] > r["mean_caution"]
    assert g["mean_late_novelty_total"] > r["mean_late_novelty_total"] > a["mean_late_novelty_total"]
    # stable mid: growing_A novelty beats fixed/no-decay/fixed-decay; small cost vs no-decay protection
    mid = c["stable_mid"]
    f, a, r, g = (mid[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"] and g["mean_novelty_total"] > r["mean_novelty_total"]
    assert g["mean_novelty_total"] > a["mean_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"]
    assert g["mean_harms"] > a["mean_harms"] and g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    # stable high: strong protection vs fixed, slight extra cost vs no-decay; novelty > fixed
    high = c["stable_high"]
    f, a, r, g = (high[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] > a["mean_harms"]
    assert g["mean_novelty_total"] > f["mean_novelty_total"]
    assert g["mean_high_fear_steps"] > a["mean_high_fear_steps"]
    # high->low: growing_A best overall novelty and late novelty near fixed,
    # retains protection below fixed, no-decay pays small late-harms cost
    hl = c["high_to_low"]
    f, a, r, g, gb = (hl[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A", "growing_B"))
    assert g["mean_novelty_total"] > f["mean_novelty_total"] and g["mean_novelty_total"] > r["mean_novelty_total"]
    assert g["mean_late_novelty_total"] >= f["mean_late_novelty_total"] - 0.05
    assert g["mean_late_novelty_total"] > a["mean_late_novelty_total"] and g["mean_late_novelty_total"] > r["mean_late_novelty_total"]
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert g["mean_harms"] < f["mean_harms"]
    assert g["mean_caution"] < a["mean_caution"] and g["mean_caution"] > 0.05
    assert g["mean_late_harms"] < f["mean_late_harms"] and g["mean_late_harms"] < r["mean_late_harms"]
    assert g["mean_late_harms"] > a["mean_late_harms"]
    assert g["mean_late_novelty_total"] > gb["mean_late_novelty_total"]
    assert g["mean_caution"] < gb["mean_caution"]
    # low->high: growing_A keeps protection near no-decay, lower harms than fixed-.003,
    # novelty above fixed, small costs vs no-decay
    lh = c["low_to_high"]
    f, a, r, g = (lh[k] for k in ("integrated", "adaptive_gate", "recover_003", "growing_A"))
    assert g["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
    assert g["mean_high_fear_steps"] <= a["mean_high_fear_steps"] + 0.05
    assert g["mean_harms"] < f["mean_harms"] and g["mean_harms"] < r["mean_harms"]
    assert g["mean_harms"] > a["mean_harms"]
    assert g["mean_novelty_total"] > f["mean_novelty_total"]
    assert g["mean_caution"] > 0.3
    assert g["mean_late_high_fear_steps"] < 1
    assert g["mean_late_harms"] < f["mean_late_harms"] and g["mean_late_harms"] < r["mean_late_harms"]
    assert g["mean_late_harms"] > a["mean_late_harms"]
    # reproducible
    s1 = simulate_safety_exploration("adaptive_gate_recover_growing", seed=5, steps=150, p_harm=0.70, p_harm_after=0.20)
    s2 = simulate_safety_exploration("adaptive_gate_recover_growing", seed=5, steps=150, p_harm=0.70, p_harm_after=0.20)
    assert s1 == s2
    print("growing caution decay comparison test passed")


def test_safe_exploration_value_boundary_caution_novelty_depends_on_alternatives():
    c = safe_value_comparison()
    for sn, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (sn, name)
        f, a, r = row["integrated"], row["adaptive_gate"], row["adaptive_recover"]
        # safety/unmet advantage is large at every safe-alternative value
        assert a["mean_high_fear_steps"] < 1 and r["mean_high_fear_steps"] < 1
        assert a["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 10
        assert a["mean_harms"] < f["mean_harms"] and r["mean_harms"] < f["mean_harms"]
        assert a["mean_unmet_integral"] < f["mean_unmet_integral"] / 10
        # chooser behavior (risky/safe counts/caution) does not depend on reward value
        assert abs(a["mean_risky_explores"] - c[0.12]["adaptive_gate"]["mean_risky_explores"]) < 1e-9
        assert abs(a["mean_safe_explores"] - c[0.12]["adaptive_gate"]["mean_safe_explores"]) < 1e-9
    low, mid, high = c[0.02], c[0.12], c[0.30]
    # low value of safe alternative: caution loses a lot of novelty
    assert low["adaptive_gate"]["mean_novelty_total"] < low["integrated"]["mean_novelty_total"] - 3
    assert low["adaptive_recover"]["mean_novelty_total"] < low["integrated"]["mean_novelty_total"] - 2
    # typical value .12: novelty roughly neutral for no-decay, slightly positive for recover
    assert abs(mid["adaptive_gate"]["mean_novelty_total"] - mid["integrated"]["mean_novelty_total"]) < 0.1
    assert mid["adaptive_recover"]["mean_novelty_total"] > mid["integrated"]["mean_novelty_total"]
    # high value .30: cautious safe exploration yields substantially MORE novelty
    assert high["adaptive_gate"]["mean_novelty_total"] > high["integrated"]["mean_novelty_total"] + 5
    assert high["adaptive_recover"]["mean_novelty_total"] > high["integrated"]["mean_novelty_total"] + 3
    # relative novelty benefit of adaptive caution increases monotonically with safe value
    deltas = [c[sn]["adaptive_gate"]["mean_novelty_total"] - c[sn]["integrated"]["mean_novelty_total"]
              for sn in (0.02, 0.12, 0.30)]
    assert all(b > a for a, b in zip(deltas, deltas[1:])), deltas
    # reproducibility
    a = simulate_safety_exploration("adaptive_gate", seed=7, steps=150, p_harm=0.45, safe_novelty=0.02)
    b = simulate_safety_exploration("adaptive_gate", seed=7, steps=150, p_harm=0.45, safe_novelty=0.02)
    assert a == b
    print("safe-alternative value boundary test passed")


def test_value_aware_low_safe_fallback_restores_novelty_but_costs_curiosity_unmet_protection():
    c = safe_value_comparison()
    low = c[0.02]
    f, r, va = low["integrated"], low["adaptive_recover"], low["adaptive_value_aware"]
    for name, d in low.items():
        assert d["total_crashes"] == 0, name
    # novelty nearly recovered to fixed level, and low-energy a bit lower
    assert va["mean_novelty_total"] > r["mean_novelty_total"] + 0.5
    assert va["mean_novelty_total"] >= f["mean_novelty_total"] - 0.1
    assert va["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    # but chronic curiosity frustration/unmet explodes and protection largely lost vs recover
    assert va["mean_unmet_integral"] > 5 * r["mean_unmet_integral"]
    assert va["mean_unmet_integral"] > 2 * f["mean_unmet_integral"]
    assert va["mean_harms"] > r["mean_harms"] and va["mean_harms"] > f["mean_harms"]
    assert va["mean_risky_explores"] > r["mean_risky_explores"]
    assert va["mean_safe_explores"] < r["mean_safe_explores"] / 5
    assert va["mean_low_energy_steps"] == 0.55 or va["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    # at/above threshold (safe novelty .06/.12/.30) behavior equals recover policy
    for sn in (0.06, 0.12, 0.30):
        row = c[sn]
        rec, v = row["adaptive_recover"], row["adaptive_value_aware"]
        assert v["total_crashes"] == 0
        for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms",
                       "mean_unmet_integral", "mean_risky_explores", "mean_safe_explores",
                       "mean_caution"):
            assert abs(v[metric] - rec[metric]) < 1e-9, (sn, metric)
    # reproducibility
    a = simulate_safety_exploration("adaptive_gate_value_aware", seed=7, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    b = simulate_safety_exploration("adaptive_gate_value_aware", seed=7, steps=150, p_harm=0.45,
                                    safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    assert a == b
    print("value-aware safe fallback tradeoff test passed")


def test_value_aware_mix_fallback_gets_modest_low_value_novelty_gain_without_unmet_blowup():
    c = safe_value_comparison()
    low = c[0.02]
    f, r, va, mx = (low[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    for name, d in low.items():
        assert d["total_crashes"] == 0, name
    # modest novelty gain over always-safe recover, far from full-rest value_aware novelty
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] + 0.5
    assert mx["mean_novelty_total"] < f["mean_novelty_total"]
    assert mx["mean_novelty_total"] < va["mean_novelty_total"]
    # unmet stays near recover, avoiding the rest-only blow-up
    assert mx["mean_unmet_integral"] < 1.2 * r["mean_unmet_integral"]
    assert mx["mean_unmet_integral"] < va["mean_unmet_integral"] / 20
    # protection nearly retained: small harm cost vs recover, far below fixed
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < r["mean_harms"] + 1.0
    assert mx["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert mx["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    assert mx["mean_risky_explores"] > r["mean_risky_explores"] and mx["mean_risky_explores"] < f["mean_risky_explores"]
    assert mx["mean_safe_explores"] > f["mean_safe_explores"] + 10
    # at/above safe-value threshold, mix equals recover behavior
    for sn in (0.06, 0.12, 0.30):
        row = c[sn]
        rec, mx2 = row["adaptive_recover"], row["adaptive_value_mix"]
        for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms", "mean_unmet_integral",
                       "mean_risky_explores", "mean_safe_explores", "mean_caution"):
            assert abs(mx2[metric] - rec[metric]) < 1e-9, (sn, metric)
    # reproducible
    s1 = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=7, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    s2 = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=7, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    assert s1 == s2
    print("value-aware mix fallback modest-gain test passed")


def test_safe_value_switch_valueaware_lockin_mix_recovers_both_directions():
    c = safe_value_switch_comparison()
    for case_name, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (case_name, name)
    # low -> high: full-rest value_aware never probes safe again; stays locked in low-value phase
    lh = c["low_to_high"]
    f, r, v, mx = (lh[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    assert v["mean_late_safe_explores"] == 0
    assert abs(v["mean_late_novelty_total"] - c["stable_low"]["adaptive_value_aware"]["mean_late_novelty_total"]) < 1e-9
    assert v["mean_late_novelty_total"] < r["mean_late_novelty_total"] / 2
    assert v["mean_unmet_integral"] > 20
    assert v["mean_harms"] > f["mean_harms"]
    # mix periodically re-probes, discovers improved value, recovers late novelty/unmet, adds whole-run novelty
    assert mx["mean_late_novelty_total"] > 2 * v["mean_late_novelty_total"]
    assert mx["mean_late_novelty_total"] > 0.95 * r["mean_late_novelty_total"]
    assert mx["mean_late_harms"] < r["mean_late_harms"]
    assert mx["mean_novelty_total"] > r["mean_novelty_total"]
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.2
    assert mx["mean_high_fear_steps"] < r["mean_high_fear_steps"]
    assert mx["mean_harms"] < f["mean_harms"]
    # high -> low: mix also improves whole/late novelty and keeps protection vs recover
    hl = c["high_to_low"]
    f, r, v, mx = (hl[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] and mx["mean_novelty_total"] > f["mean_novelty_total"]
    assert mx["mean_late_novelty_total"] > r["mean_late_novelty_total"]
    assert mx["mean_harms"] < r["mean_harms"] and mx["mean_late_harms"] < r["mean_late_harms"]
    assert mx["mean_high_fear_steps"] < 1
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.2
    assert mx["mean_late_risky_explores"] > r["mean_late_risky_explores"]
    assert mx["mean_late_safe_explores"] < r["mean_late_safe_explores"]
    # full-rest value_aware loses protection / accumulates unmet during high->low transition
    assert v["mean_harms"] > r["mean_harms"]
    assert v["mean_unmet_integral"] > 10 * r["mean_unmet_integral"]
    # stable high: value-aware/mix same as recover (EMA stays above threshold)
    sh = c["stable_high"]
    for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms", "mean_unmet_integral", "mean_risky_explores", "mean_safe_explores"):
        assert abs(sh["adaptive_value_mix"][metric] - sh["adaptive_recover"][metric]) < 1e-9, metric
    # reproducible
    s1 = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=11, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125)
    s2 = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=11, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125)
    assert s1 == s2
    print("safe-value switch lock-in/recovery test passed")


def test_value_aware_mix_robust_across_low_high_harm_while_full_rest_valueaware_fails():
    c = value_aware_danger_robustness()
    for ph, row in c.items():
        for name, d in row.items():
            assert d["total_crashes"] == 0, (ph, name)
    # low harm .20: mix slightly beats recover on novelty/harms/lowE, keeps unmet tiny
    low = c["0.2"]
    f, r, v, mx = (low[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    assert mx["mean_novelty_total"] > r["mean_novelty_total"]
    assert mx["mean_harms"] < r["mean_harms"]
    assert mx["mean_low_energy_steps"] < r["mean_low_energy_steps"]
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.5
    assert mx["mean_unmet_integral"] < f["mean_unmet_integral"]
    assert mx["mean_high_fear_steps"] < 1 and mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 5
    # full-rest value_aware at low harm buys slightly more novelty than fixed but unmet far above recover/fixed
    assert v["mean_novelty_total"] > f["mean_novelty_total"]
    assert v["mean_unmet_integral"] > f["mean_unmet_integral"] * 2
    assert v["mean_unmet_integral"] > r["mean_unmet_integral"] * 10
    assert v["mean_harms"] > r["mean_harms"]
    # high harm .70: mix retains safety/unmet near recover, small extra novelty & small harm cost
    high = c["0.7"]
    f, r, v, mx = (high[k] for k in ("integrated", "adaptive_recover", "adaptive_value_aware", "adaptive_value_mix"))
    assert mx["mean_novelty_total"] > r["mean_novelty_total"] and mx["mean_novelty_total"] < f["mean_novelty_total"]
    assert mx["mean_harms"] > r["mean_harms"] and mx["mean_harms"] < r["mean_harms"] + 1
    assert mx["mean_harms"] < f["mean_harms"]
    assert mx["mean_high_fear_steps"] < 2 and mx["mean_high_fear_steps"] < f["mean_high_fear_steps"] / 20
    assert mx["mean_unmet_integral"] < r["mean_unmet_integral"] * 1.2
    # full-rest value_aware at high harm is catastrophic: harms worse than fixed, unmet enormous
    assert v["mean_harms"] > f["mean_harms"] and v["mean_harms"] > r["mean_harms"]
    assert v["mean_unmet_integral"] > 50
    assert v["mean_safe_explores"] < r["mean_safe_explores"] / 10
    print("value-aware mix danger-level robustness test passed")


def test_mix_probe_period_tradeoff_and_curiosity_threshold_is_inert_here():
    sw = mix_probe_sweep()
    ps = sw["periods"]
    for per, d in ps.items():
        assert d["total_crashes"] == 0, per
    # more infrequent probing -> monotonic novelty gain and harm cost as period grows
    nov = [ps[p]["mean_novelty_total"] for p in (1, 2, 3, 4, 5, 8)]
    harms = [ps[p]["mean_harms"] for p in (1, 2, 3, 4, 5, 8)]
    assert all(b > a for a, b in zip(nov, nov[1:])), nov
    assert all(b > a for a, b in zip(harms, harms[1:])), harms
    # period3 is a compromise: modest novelty gain, harms small vs period1, unmet unchanged
    assert ps[3]["mean_novelty_total"] > ps[1]["mean_novelty_total"] + 0.5
    assert ps[3]["mean_harms"] > ps[1]["mean_harms"] and ps[3]["mean_harms"] < ps[1]["mean_harms"] + 1
    assert ps[3]["mean_unmet_integral"] < ps[1]["mean_unmet_integral"] * 1.2
    # period4 gains more novelty but pays more harms; period8 unmet blows up
    assert ps[4]["mean_novelty_total"] > ps[3]["mean_novelty_total"]
    assert ps[4]["mean_harms"] > ps[3]["mean_harms"] + 0.8
    assert ps[8]["mean_unmet_integral"] > ps[1]["mean_unmet_integral"] * 10
    assert ps[8]["mean_harms"] > ps[4]["mean_harms"] + 1
    # curiosity threshold .78-.95 is completely inert in this model/grid (period3 covers those states)
    cts = sw["curiosity_thresholds"]
    base = cts[0.85]
    for ct, d in cts.items():
        assert d["total_crashes"] == 0
        for metric in ("mean_novelty_total", "mean_high_fear_steps", "mean_harms",
                       "mean_unmet_integral", "mean_low_energy_steps", "mean_risky_explores",
                       "mean_safe_explores", "mean_caution"):
            assert abs(d[metric] - base[metric]) < 1e-9, (ct, metric)
    # reproducible
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_period=4, mix_curiosity_threshold=0.85)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_period=4, mix_curiosity_threshold=0.85)
    assert a == b
    print("mix probe-period/curiosity-threshold sensitivity test passed")


def test_curiosity_need_probe_activates_at_long_period_low_thresholds_with_costs():
    sw = mix_need_probe_sweep()
    for per, row in sw.items():
        for ct, d in row.items():
            assert d["total_crashes"] == 0, (per, ct)
    p8 = sw["8"]
    # at period 8, low curiosity thresholds force more safe probes: lower harms/unmet, similar/lower novelty
    assert p8["0.4"]["mean_unmet_integral"] < 0.3 and p8["0.4"]["mean_harms"] < 17.0
    assert p8["0.4"]["mean_safe_explores"] > p8["0.9"]["mean_safe_explores"] + 10
    # raising threshold lets curiosity/unmet blow up, while buying some novelty
    assert p8["0.8"]["mean_unmet_integral"] > 1.0
    assert p8["0.9"]["mean_unmet_integral"] > 5.0
    assert p8["0.95"]["mean_unmet_integral"] > 8.0
    assert p8["0.9"]["mean_novelty_total"] > p8["0.4"]["mean_novelty_total"] + 0.5
    assert p8["0.9"]["mean_harms"] > p8["0.4"]["mean_harms"] + 1.5
    # period 5: threshold .4-.7 keeps unmet low; .9/.95 clearly activate (unmet explodes)
    p5 = sw["5"]
    assert p5["0.4"]["mean_unmet_integral"] < 0.3 and p5["0.4"]["mean_harms"] < 17.0
    assert p5["0.9"]["mean_unmet_integral"] > 1.0
    assert p5["0.95"]["mean_unmet_integral"] > 2.0
    assert p5["0.95"]["mean_unmet_integral"] > p5["0.4"]["mean_unmet_integral"] * 5
    # periodically probing every 5 steps with a low need threshold can nearly match period3 on novelty
    # while slightly lowering harms/unmet, at some safe-exploration cost; not a clear free win
    assert abs(p5["0.4"]["mean_novelty_total"] - 11.0) < 0.3
    # reproducibility
    a = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_period=8, mix_curiosity_threshold=0.4)
    b = simulate_safety_exploration("adaptive_gate_value_aware_mix", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_period=8, mix_curiosity_threshold=0.4)
    assert a == b
    print("mix need-probe activation at long periods test passed")


def test_pure_curiosity_triggered_probe_no_timer_matches_period3_novelty_lower_harms_unmet():
    sw = pure_curiosity_probe_sweep()
    th = sw["thresholds"]
    rec, mix3 = sw["recover"], sw["mix_period3"]
    for ct, d in th.items():
        assert d["total_crashes"] == 0, ct
        assert d["mean_high_fear_steps"] < 1.0
        assert d["mean_unmet_integral"] < 0.5, ct
    # ct=.4: matches period3 novelty, slightly lower harms/unmet/lowE, tiny highF difference
    p4 = th[0.40]
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] + 0.5
    assert p4["mean_novelty_total"] >= mix3["mean_novelty_total"] - 0.05
    assert p4["mean_harms"] < mix3["mean_harms"]
    assert p4["mean_unmet_integral"] <= rec["mean_unmet_integral"] * 1.1
    assert p4["mean_low_energy_steps"] < rec["mean_low_energy_steps"]
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 1
    # threshold .75: more novelty than ct=.4 but much higher harms; unmet still bounded (<.5) unlike timer
    p75 = th[0.75]
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 2
    assert p75["mean_safe_explores"] < p4["mean_safe_explores"] - 10
    assert p75["mean_unmet_integral"] < 0.5
    # reproducibility
    a = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_curiosity_threshold=0.40)
    b = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=3, steps=150, p_harm=0.45,
                                     safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06,
                                     mix_curiosity_threshold=0.40)
    assert a == b
    print("pure curiosity-triggered probe test passed")


def test_pure_curiosity_probe_relearns_safe_value_and_handles_danger_ends_with_tradeoffs():
    c = pure_curiosity_boundary_comparison()
    for section in c.values():
        for row in section.values():
            for d in row.values():
                assert d["total_crashes"] == 0
    # low -> high safe value: valueaware locks out; pure ct.4 relearns and beats recover/mix3 on whole novelty
    lh = c["switch"]["low_to_high"]
    rec, va, mix3, p4, p75 = (lh[k] for k in ("recover", "valueaware", "mix_period3", "pure_ct04", "pure_ct075"))
    assert va["mean_late_safe_explores"] == 0 and va["mean_unmet_integral"] > 20
    assert p4["mean_late_safe_explores"] > 25
    assert p4["mean_late_novelty_total"] > 2 * va["mean_late_novelty_total"]
    assert abs(p4["mean_late_novelty_total"] - rec["mean_late_novelty_total"]) < 0.1
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] and p4["mean_novelty_total"] > mix3["mean_novelty_total"]
    assert p4["mean_harms"] < mix3["mean_harms"] and abs(p4["mean_harms"] - rec["mean_harms"]) < 0.1
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_late_harms"] < rec["mean_late_harms"]
    # ct.75 buys more novelty/late novelty than ct.4 but pays more harm/highF/unmet
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.5
    assert p75["mean_harms"] > p4["mean_harms"] + 1
    assert p75["mean_unmet_integral"] > p4["mean_unmet_integral"]
    # high -> low: pure ct.4 roughly matches/edges mix3, beats recover on novelty with harms below recover
    hl = c["switch"]["high_to_low"]
    rec, va, mix3, p4, p75 = (hl[k] for k in ("recover", "valueaware", "mix_period3", "pure_ct04", "pure_ct075"))
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"]
    assert p4["mean_novelty_total"] > mix3["mean_novelty_total"]
    assert p4["mean_harms"] < rec["mean_harms"] and abs(p4["mean_harms"] - mix3["mean_harms"]) < 0.1
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_late_novelty_total"] > rec["mean_late_novelty_total"]
    assert p4["mean_late_harms"] < rec["mean_late_harms"]
    assert va["mean_unmet_integral"] > 10 * rec["mean_unmet_integral"]
    assert p75["mean_harms"] > p4["mean_harms"] + 1 and p75["mean_unmet_integral"] > p4["mean_unmet_integral"]
    # low danger .20: pure ct.4 strong; ct.75 gains more novelty with nearly same harms, tiny unmet
    low = c["danger"]["0.2"]
    rec, p4, p75 = low["recover"], low["pure_ct04"], low["pure_ct075"]
    assert p4["mean_novelty_total"] > rec["mean_novelty_total"] + 0.2
    assert p4["mean_harms"] < rec["mean_harms"] + 0.1
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p4["mean_low_energy_steps"] < rec["mean_low_energy_steps"]
    assert p75["mean_novelty_total"] > p4["mean_novelty_total"] + 0.8
    assert abs(p75["mean_harms"] - p4["mean_harms"]) < 0.1
    assert p75["mean_safe_explores"] < p4["mean_safe_explores"] - 5
    # high danger .70: pure ct.4 similar to recover/mix3 with small harm cost, slightly lower novelty; ct.75 worse harm/unmet
    high = c["danger"]["0.7"]
    rec, mix3, p4, p75 = (high[k] for k in ("recover", "mix_period3", "pure_ct04", "pure_ct075"))
    assert p4["mean_novelty_total"] < rec["mean_novelty_total"] and rec["mean_novelty_total"] - p4["mean_novelty_total"] < 0.3
    assert p4["mean_harms"] > rec["mean_harms"] and p4["mean_harms"] < rec["mean_harms"] + 1
    assert p4["mean_high_fear_steps"] < rec["mean_high_fear_steps"]
    assert p4["mean_low_energy_steps"] < rec["mean_low_energy_steps"]
    assert p4["mean_unmet_integral"] < rec["mean_unmet_integral"] * 1.2
    assert p75["mean_harms"] > rec["mean_harms"] + 1.5
    assert p75["mean_unmet_integral"] > p4["mean_unmet_integral"] * 1.2
    assert p75["mean_high_fear_steps"] > p4["mean_high_fear_steps"]
    # reproducible
    a = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=13, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125,
                                     caution_safe_decay=0.003, safe_value_threshold=0.06, mix_curiosity_threshold=0.40)
    b = simulate_safety_exploration("adaptive_gate_value_aware_need", seed=13, steps=250, p_harm=0.45,
                                     safe_novelty=0.02, safe_novelty_after=0.30, switch_step=125,
                                     caution_safe_decay=0.003, safe_value_threshold=0.06, mix_curiosity_threshold=0.40)
    assert a == b
    print("pure curiosity-probe boundaries (safe-value reversal/danger) test passed")


if __name__ == "__main__":
    test_moderate_danger_integrated_triple_gate_dominates_single_gates()
    test_dangerous_and_safe_regimes_tradeoffs_hold()
    test_random_seed_reproducible_and_numeric_only()
    test_adaptive_caution_gate_reduces_harm_high_fear_unmet_at_small_low_danger_novelty_cost()
    test_caution_danger_switches_sticky_but_safe_alternative_limits_novelty_cost()
    test_safe_period_caution_decay_recovers_low_danger_without_losing_protection()
    test_caution_decay_sweep_smooth_tradeoff_and_cliff_no_unique_optimum()
    test_growing_decay_approaches_fixed_low_danger_and_respects_protection_tradeoffs()
    test_safe_exploration_value_boundary_caution_novelty_depends_on_alternatives()
    test_value_aware_low_safe_fallback_restores_novelty_but_costs_curiosity_unmet_protection()
    test_value_aware_mix_fallback_gets_modest_low_value_novelty_gain_without_unmet_blowup()
    test_safe_value_switch_valueaware_lockin_mix_recovers_both_directions()
    test_value_aware_mix_robust_across_low_high_harm_while_full_rest_valueaware_fails()
    test_mix_probe_period_tradeoff_and_curiosity_threshold_is_inert_here()
    test_curiosity_need_probe_activates_at_long_period_low_thresholds_with_costs()
    test_pure_curiosity_triggered_probe_no_timer_matches_period3_novelty_lower_harms_unmet()
    test_pure_curiosity_probe_relearns_safe_value_and_handles_danger_ends_with_tradeoffs()
