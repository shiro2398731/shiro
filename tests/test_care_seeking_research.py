"""Tests for isolated care-seeking vs self-soothing trust toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.care_seeking_research import (  # noqa: E402
    simulate_care_seeking, summarize_care_seeking, trust_epsilon_sweep,
    trust_dual_threshold_sweep, trust_memory_comparison, trust_policy_comparison,
    trust_window_sweep,
)


def test_reliable_and_unreliable_caregiver():
    rel = {p: summarize_care_seeking(p, p_care=0.85) for p in ("always_self", "always_seek", "trust")}
    assert rel["trust"]["mean_fear"] < rel["always_self"]["mean_fear"]
    assert rel["trust"]["mean_seeks"] > 20 and rel["trust"]["mean_care_successes"] > 20
    assert rel["trust"]["total_crashes"] == 0 and rel["trust"]["mean_high_fear_steps"] == 0
    unrel = {p: summarize_care_seeking(p, p_care=0.15) for p in ("always_self", "always_seek", "trust")}
    # always seeking an unreliable caregiver is disastrous; trust learns to self-soothe
    assert unrel["always_seek"]["mean_high_fear_steps"] > 100
    assert unrel["always_seek"]["mean_low_energy_steps"] > 20
    assert unrel["trust"]["total_crashes"] == 0 and unrel["trust"]["mean_low_energy_steps"] < 0.5
    assert unrel["trust"]["mean_high_fear_steps"] < 1 and unrel["trust"]["mean_unmet_integral"] < 0.2
    assert unrel["trust"]["mean_seeks"] < 15 and unrel["trust"]["mean_self_soothes"] > 50
    print("care seeking reliable/unreliable test passed")


def test_caregiver_switch_down_adaptation_and_switch_up_lockin():
    down = {p: summarize_care_seeking(p, p_care=0.85, switch_to=0.15) for p in ("always_self", "always_seek", "trust")}
    # reliable -> unreliable: trust adapts, always_seek deteriorates badly
    assert down["always_seek"]["mean_high_fear_steps"] > 100 and down["always_seek"]["mean_low_energy_steps"] > 20
    assert down["trust"]["total_crashes"] == 0
    assert down["trust"]["mean_high_fear_steps"] < max(20, 0.2 * down["always_seek"]["mean_high_fear_steps"])
    assert down["trust"]["mean_unmet_integral"] < down["always_seek"]["mean_unmet_integral"] / 5
    assert down["trust"]["mean_seeks"] > 10 and down["trust"]["mean_self_soothes"] > 20
    # unreliable -> reliable: trust fails to re-discover available care (lock-in limitation)
    up = {p: summarize_care_seeking(p, p_care=0.15, switch_to=0.85) for p in ("always_self", "always_seek", "trust")}
    assert up["trust"]["mean_seeks"] < 20 and up["trust"]["mean_self_soothes"] > 50
    assert up["trust"]["mean_fear"] > up["always_seek"]["mean_fear"] + 0.02
    assert up["trust"]["total_crashes"] == 0
    # reproducibility
    assert simulate_care_seeking("trust", seed=5, steps=120).__dict__ == simulate_care_seeking("trust", seed=5, steps=120).__dict__
    print("care seeking adaptation/lock-in test passed")


def test_trust_epsilon_sweep_tradeoff_no_full_recovery():
    eps = (0.05, 0.10, 0.15, 0.20, 0.30)
    sw = trust_epsilon_sweep(eps)
    always_seek_up = summarize_care_seeking("always_seek", p_care=0.15, switch_to=0.85)
    # no crashes across any case/eps in this benign toy regime
    for e in eps:
        for case, d in sw[e].items():
            assert d["total_crashes"] == 0, (e, case)
    # unreliable: more exploration means more failed bids, costs rise with eps
    seeks = [sw[e]["unreliable"]["mean_seeks"] for e in eps]
    lowe = [sw[e]["unreliable"]["mean_low_energy_steps"] for e in eps]
    highf = [sw[e]["unreliable"]["mean_high_fear_steps"] for e in eps]
    assert all(b > a for a, b in zip(seeks, seeks[1:]))
    assert all(b >= a for a, b in zip(lowe, lowe[1:]))
    assert all(b >= a for a, b in zip(highf, highf[1:]))
    assert sw[0.30]["unreliable"]["mean_high_fear_steps"] > 0
    # down switch: costs also rise monotonically with eps
    for metric in ("mean_low_energy_steps", "mean_high_fear_steps", "mean_unmet_integral"):
        vals = [sw[e]["down_85_to_15"][metric] for e in eps]
        assert all(b > a for a, b in zip(vals, vals[1:])), (metric, vals)
    # up switch: seeking/successes rise with eps, but fear improvement is small
    # and remains worse than always_seek even at eps=.30
    ups = [sw[e]["up_15_to_85"]["mean_seeks"] for e in eps]
    succ = [sw[e]["up_15_to_85"]["mean_care_successes"] for e in eps]
    fear = [sw[e]["up_15_to_85"]["mean_fear"] for e in eps]
    assert all(b > a for a, b in zip(ups, ups[1:]))
    assert all(b > a for a, b in zip(succ, succ[1:]))
    assert min(fear) >= always_seek_up["mean_fear"] + 0.02
    assert max(fear) - min(fear) <= 0.05
    print("trust epsilon tradeoff/no full recovery test passed")


def test_trust_window_k4_balance_and_window_size_tradeoff():
    ks = (2, 3, 4, 6, 8, 12, 20)
    sw = trust_window_sweep(ks)
    for k in ks:
        for case, d in sw[k].items():
            assert d["total_crashes"] == 0, (k, case)
    # reliable: K2 is noisy/over-self-soothing; larger windows approach all-history
    assert sw[2]["reliable"]["mean_self_soothes"] > sw[4]["reliable"]["mean_self_soothes"] * 1.5
    assert sw[2]["reliable"]["mean_fear"] > sw[4]["reliable"]["mean_fear"]
    assert sw[4]["reliable"]["mean_fear"] > sw[8]["reliable"]["mean_fear"]
    # down: K4 adapts nearly cleanly; longer windows lag progressively
    assert sw[4]["down_85_to_15"]["mean_high_fear_steps"] < 0.1
    assert sw[4]["down_85_to_15"]["mean_unmet_integral"] < 0.05
    assert sw[4]["down_85_to_15"]["mean_high_fear_steps"] < sw[12]["down_85_to_15"]["mean_high_fear_steps"] < sw[20]["down_85_to_15"]["mean_high_fear_steps"]
    # up: smaller window discovers renewed care more; still worse than always_seek
    always_seek_up = summarize_care_seeking("always_seek", p_care=0.15, switch_to=0.85)
    assert sw[2]["up_15_to_85"]["mean_fear"] < sw[4]["up_15_to_85"]["mean_fear"] < sw[8]["up_15_to_85"]["mean_fear"]
    assert sw[2]["up_15_to_85"]["mean_care_successes"] > sw[4]["up_15_to_85"]["mean_care_successes"] > sw[8]["up_15_to_85"]["mean_care_successes"]
    for k in ks:
        assert sw[k]["up_15_to_85"]["mean_fear"] > always_seek_up["mean_fear"] + 0.01
    # K4 vs all-history tradeoff summary
    cmp = trust_memory_comparison()["down_85_to_15"]
    assert sw[4]["down_85_to_15"]["mean_high_fear_steps"] < cmp["trust_all_history"]["mean_high_fear_steps"]
    assert sw[4]["down_85_to_15"]["mean_unmet_integral"] < cmp["trust_all_history"]["mean_unmet_integral"]
    print("trust window K4 balance/window-size tradeoff test passed")


def test_dual_memory_change_detection_steady_and_down_help_but_weak_up():
    c = trust_policy_comparison()
    for case_name, case in c.items():
        for name, d in case.items():
            assert d["total_crashes"] == 0, (case_name, name)
            if not (case_name == "down_85_to_15" and name == "all_history"):
                assert d["mean_low_energy_steps"] == 0, (case_name, name)
    rel = c["reliable"]
    # dual stays nearly as calm as all-history, much calmer than short windows
    assert rel["dual_k4"]["mean_fear"] < rel["window_4"]["mean_fear"] < rel["window_2"]["mean_fear"]
    assert rel["dual_k4"]["mean_self_soothes"] < rel["window_4"]["mean_self_soothes"] < rel["window_2"]["mean_self_soothes"]
    assert rel["dual_k4"]["mean_fear"] <= rel["all_history"]["mean_fear"] + 0.005
    # unreliable steady state: all trust variants safe
    for name in ("all_history", "window_2", "window_4", "dual_k4"):
        assert c["unreliable"][name]["mean_high_fear_steps"] < 1
        assert c["unreliable"][name]["mean_seeks"] < 15
    # down shift: dual adapts far better than all-history, slightly lagging window4
    down = c["down_85_to_15"]
    assert down["dual_k4"]["mean_high_fear_steps"] < 0.5
    assert down["dual_k4"]["mean_unmet_integral"] < 0.2
    assert down["dual_k4"]["mean_high_fear_steps"] < down["all_history"]["mean_high_fear_steps"] / 5
    assert down["dual_k4"]["mean_high_fear_steps"] > down["window_4"]["mean_high_fear_steps"]
    # up shift: dual only slightly beats all-history and remains worse than both windows
    up = c["up_15_to_85"]
    assert up["dual_k4"]["mean_fear"] < up["all_history"]["mean_fear"]
    assert up["dual_k4"]["mean_fear"] > up["window_4"]["mean_fear"] > up["window_2"]["mean_fear"]
    assert up["dual_k4"]["mean_fear"] > up["window_4"]["mean_fear"] + 0.01
    # reproducibility
    a = simulate_care_seeking("trust_dual", seed=9, steps=150, p_care=0.15, switch_to=0.85)
    b = simulate_care_seeking("trust_dual", seed=9, steps=150, p_care=0.15, switch_to=0.85)
    assert a == b
    print("dual-memory change-detection tradeoff test passed")


def test_dual_threshold2_improves_up_down_at_small_steady_cost():
    sw = trust_dual_threshold_sweep()
    for cfg in ((4, 2), (4, 3), (4, 4), (3, 2)):
        for case, d in sw[cfg].items():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0, (cfg, case)
            assert d["mean_high_fear_steps"] < 1, (cfg, case)
    k4t2, k4t3, k4t4, k3t2 = sw[(4, 2)], sw[(4, 3)], sw[(4, 4)], sw[(3, 2)]
    # reliable steady state: lower threshold = more reset noise (small cost)
    assert k4t2["reliable"]["mean_self_soothes"] > k4t3["reliable"]["mean_self_soothes"] > k4t4["reliable"]["mean_self_soothes"]
    assert k4t2["reliable"]["mean_fear"] > k4t3["reliable"]["mean_fear"] > k4t4["reliable"]["mean_fear"]
    assert k4t2["reliable"]["mean_self_soothes"] < 6
    # unreliable steady state remains safe
    for d in (k4t2, k4t3, k4t4, k3t2):
        assert d["unreliable"]["mean_seeks"] < 10
    # down shift: threshold2 nearly eliminates high-fear/unmet cost
    assert k4t2["down_85_to_15"]["mean_high_fear_steps"] < 0.05
    assert k4t2["down_85_to_15"]["mean_unmet_integral"] < 0.02
    assert k4t2["down_85_to_15"]["mean_unmet_integral"] < k4t3["down_85_to_15"]["mean_unmet_integral"] < k4t4["down_85_to_15"]["mean_unmet_integral"]
    # up shift: threshold2 substantially improves over threshold3/4 and matches window K4
    assert k4t2["up_15_to_85"]["mean_fear"] < k4t3["up_15_to_85"]["mean_fear"] - 0.01
    assert k4t2["up_15_to_85"]["mean_seeks"] > k4t3["up_15_to_85"]["mean_seeks"]
    assert k4t2["up_15_to_85"]["mean_care_successes"] > k4t3["up_15_to_85"]["mean_care_successes"]
    win = trust_policy_comparison()["up_15_to_85"]["window_4"]
    assert abs(k4t2["up_15_to_85"]["mean_fear"] - win["mean_fear"]) < 0.005
    # K3 threshold2 beats K4 on reliable fear but is worse on upward relearning
    assert k3t2["reliable"]["mean_fear"] < k4t2["reliable"]["mean_fear"]
    assert k3t2["up_15_to_85"]["mean_fear"] > k4t2["up_15_to_85"]["mean_fear"]
    print("dual threshold-2 improvement/tradeoff test passed")


if __name__ == "__main__":
    test_reliable_and_unreliable_caregiver()
    test_caregiver_switch_down_adaptation_and_switch_up_lockin()
    test_trust_epsilon_sweep_tradeoff_no_full_recovery()
    test_trust_window_k4_balance_and_window_size_tradeoff()
    test_dual_memory_change_detection_steady_and_down_help_but_weak_up()
    test_dual_threshold2_improves_up_down_at_small_steady_cost()
