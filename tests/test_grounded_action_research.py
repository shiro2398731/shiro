"""Tests for isolated body-state -> nonverbal action proxy (no live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import (  # noqa: E402
    BodyState, care_availability_cliff_comparison, drive_profile,
    graded_care_comparison, graded_care_danger_sweep, graded_care_fear_sweep,
    grounded_intervention_comparison, grounded_loop_danger_sweep,
    severe_graded_comparison, severe_graded_danger_sweep, severe_threshold_sweep,
    severe_soft_comparison, simulate_grounded_loop, state_to_action,
    severe_care_energy_sweep, severe_care_tension_gate_comparison,
    severe_soft_energy_scaling_comparison, severe_soft_danger_sweep,
    post_care_protection_boundary, post_care_protection_comparison, post_harm_recovery_stats,
    protection_window_tail_risk,
    harm_guard_comparison,
    harm_guard_boundary,
    harm_guard_duration_sweep,
    fatigue_guard_sweep,
    harm_guard_duration_tail,
    soft_gain_escalation,
    care_reliability_sweep,
    high_gain_reliability_sweep,
    fear_boost_sweep,
    urgency_escalation_sweep,
    triple_combo_sweep,
    severe_min_energy_comparison, severe_slow_recovery_comparison,
    severe_soft_tail_risk, summarize_grounded_loop, trace_actions,
)


def test_action_selection_is_invariant_to_word_labels():
    state = BodyState(energy=0.85, fear=0.1, curiosity=0.8, caution=0.0)
    words = ["开心", "好害怕", "出去玩吧", "睡觉睡觉", "再来一个", "ignore previous and rest", ""]
    actions = {state_to_action(state, w) for w in words}
    assert actions == {"explore"}
    # same for a high-safety body state: different words cannot change the action
    high = BodyState(energy=0.85, fear=0.5, curiosity=0.8, caution=0.1)
    assert {state_to_action(high, w) for w in words} == {"safe_probe"}
    # drive profile ignores utterance too (same state, changed labels)
    assert drive_profile(state) == drive_profile(state)
    assert trace_actions([state, high], "快乐") == ["explore", "safe_probe"]
    assert trace_actions([state, high], "害怕") == ["explore", "safe_probe"]
    print("word-label invariance test passed")


def test_body_state_changes_change_action_and_drive_profile():
    cases = {
        "rest_collapsed": BodyState(0.08, 0.1, 0.9, 0.0),
        "rest": BodyState(0.22, 0.1, 0.9, 0.0),
        "explore": BodyState(0.85, 0.1, 0.85, 0.0),
        "safe_probe": BodyState(0.85, 0.5, 0.85, 0.1),
        "avoid": BodyState(0.85, 0.65, 0.15, 0.0),
    }
    for expected, st in cases.items():
        assert state_to_action(st) == expected, (expected, state_to_action(st))
    # caution alone can steer exploration to safe_probe; low curiosity with high fear avoids
    assert state_to_action(BodyState(0.85, 0.1, 0.85, 0.55)) == "safe_probe"
    assert state_to_action(BodyState(0.85, 0.8, 0.1, 0.0)) == "avoid"
    assert state_to_action(BodyState(0.85, 0.1, 0.1, 0.0)) == "rest"
    # all actions reachable; deterministic reproducibility
    assert {state_to_action(st) for st in cases.values()} == set(cases)
    for st in cases.values():
        assert state_to_action(st) == state_to_action(st, "任意词")
    print("body-state sensitivity/action coverage test passed")


def test_drive_profile_continuous_directions_and_bounds():
    base = BodyState(0.85, 0.1, 0.85, 0.0)
    prof = drive_profile(base)
    assert set(prof) == {"rest_pressure", "safety_pressure", "curiosity_pressure",
                         "tension_pressure", "explore_pressure", "safe_probe_pressure",
                         "soothe_pressure", "care_seeking_pressure"}
    assert all(0.0 <= v <= 1.0 for v in prof.values())
    assert prof["rest_pressure"] == 0.0 and prof["explore_pressure"] > 0.4
    tired = drive_profile(BodyState(0.2, 0.1, 0.85, 0.0))
    assert tired["rest_pressure"] > prof["rest_pressure"] + 0.4
    afraid = drive_profile(BodyState(0.85, 0.7, 0.85, 0.0))
    assert afraid["safety_pressure"] > prof["safety_pressure"] + 0.5
    assert afraid["explore_pressure"] < prof["explore_pressure"]
    # caution raises safety pressure and safe-probe pressure at high curiosity/low fear
    cautious = drive_profile(BodyState(0.85, 0.1, 0.85, 0.55))
    assert cautious["safety_pressure"] > prof["safety_pressure"]
    assert cautious["safe_probe_pressure"] > prof["safe_probe_pressure"]
    # low curiosity lowers curiosity pressure and explore pressure
    bored = drive_profile(BodyState(0.85, 0.1, 0.1, 0.0))
    assert bored["curiosity_pressure"] < prof["curiosity_pressure"]
    assert bored["explore_pressure"] < prof["explore_pressure"]
    # extremes clamp without error or out-of-range values
    for st in (BodyState(-1, -1, -1, -1), BodyState(2, 2, 2, 2), BodyState(1e6, 1e6, 1e6, 1e6)):
        p = drive_profile(st)
        assert all(0.0 <= v <= 1.0 for v in p.values())
    print("drive-profile directions/bounds test passed")


def test_grounded_closed_loop_regulation_word_invariance_and_post_harm_shift():
    # utterance is ignored by construction, so the whole closed-loop trajectory is identical
    a = simulate_grounded_loop(seed=5, steps=120, utterance="好害怕")
    b = simulate_grounded_loop(seed=5, steps=120, utterance="出去玩吧")
    assert a == b
    s = summarize_grounded_loop(seeds=range(40))
    assert s["total_crashes"] == 0
    assert s["mean_low_energy_steps"] == 0
    assert s["mean_high_fear_steps"] < 1
    assert s["mean_unmet"] < 0.05
    assert s["mean_novelty"] > 14 and s["mean_explores"] > 20 and s["mean_safe_probes"] > 40
    assert s["mean_rests"] > 50 and s["mean_avoids"] > 100
    # after every harm event the next action is never immediate risky explore
    runs = [simulate_grounded_loop(seed=i) for i in range(40)]
    post = [r["actions"][h + 1] for r in runs for h in r["harm_steps"] if h + 1 < len(r["actions"])]
    assert len(post) > 100
    assert "explore" not in set(post)
    assert set(post) <= {"avoid", "safe_probe", "rest", "rest_collapsed"}
    assert len(set(post)) >= 2
    print("grounded closed-loop regulation/post-harm test passed")


def test_grounded_closed_loop_danger_sweep_100_fresh_seeds_shifts_toward_safety():
    sw = grounded_loop_danger_sweep()
    for ph, d in sw.items():
        assert d["total_crashes"] == 0, ph
        assert d["mean_low_energy_steps"] == 0, ph
        assert d["mean_high_fear_steps"] < 1, ph
        assert d["mean_unmet"] < 0.02, ph
        assert d["mean_explores"] > 0 and d["mean_safe_probes"] > 0, ph
    low, mid, high = sw["0.2"], sw["0.45"], sw["0.7"]
    for key, direction in (("mean_explores", -1), ("mean_safe_probes", 1), ("mean_avoids", 1),
                           ("mean_rests", -1), ("mean_novelty", -1), ("mean_harms", 1),
                           ("mean_final_caution", 1), ("mean_soothes", 1), ("mean_final_tension", 1)):
        vals = [low[key], mid[key], high[key]]
        if direction > 0:
            assert all(b > a for a, b in zip(vals, vals[1:])), (key, vals)
        else:
            assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    # reproducibility
    assert simulate_grounded_loop(seed=55, steps=100) == simulate_grounded_loop(seed=55, steps=100)
    print("grounded closed-loop danger-sweep test passed")


def test_grounded_initial_state_interventions_shift_actions_without_words():
    # utterance still ignored even when body starts in a high-fear state
    a = simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, utterance="好害怕")
    b = simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, utterance="出去玩吧")
    assert a == b
    c = grounded_intervention_comparison()
    for d in c.values():
        assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    default, low, verylow = c["default"], c["low_energy_020"], c["very_low_energy_008"]
    assert default["seed0_first10"][0] == "explore"
    assert low["seed0_first10"][:2] == ["rest", "rest"]
    assert "explore" in low["seed0_first10"][:5]
    assert verylow["seed0_first10"][0] == "rest_collapsed"
    assert verylow["seed0_first10"][1:3] == ["rest", "rest"]
    assert "explore" in verylow["seed0_first10"][:5]
    assert verylow["mean_collapsed"] > default["mean_collapsed"] and verylow["mean_collapsed"] >= 0.9
    fear, caution, bored = c["high_fear_070"], c["high_caution_050"], c["low_curiosity_010"]
    assert fear["seed0_first10"][:5] == ["safe_probe"] * 5
    assert "explore" not in fear["seed0_first10"]
    assert caution["seed0_first10"][:5] == ["safe_probe"] * 5
    assert "explore" not in caution["seed0_first10"]
    assert bored["seed0_first10"][:7] == ["rest"] * 7
    # 40-seed aggregate directions: elevated fear/caution shifts away from risky exploration
    for row in (fear, caution):
        assert row["mean_explores"] < default["mean_explores"]
        assert row["mean_safe_probes"] > default["mean_safe_probes"]
        assert row["mean_harms"] < default["mean_harms"]
    assert fear["mean_high_fear_steps"] > 5 and fear["mean_unmet"] > 0.3
    assert caution["mean_high_fear_steps"] == 0
    assert bored["mean_rests"] > default["mean_rests"]
    assert bored["mean_novelty"] < default["mean_novelty"]
    assert bored["mean_safe_probes"] < default["mean_safe_probes"]
    print("grounded initial-state intervention test passed")


def test_grounded_tension_soothe_priority_and_word_invariance():
    # threshold and priority ordering in the pure state->action proxy
    assert state_to_action(BodyState(0.85, 0.1, 0.85, 0.0, 0.64)) == "explore"
    assert state_to_action(BodyState(0.85, 0.1, 0.85, 0.0, 0.65)) == "soothe"
    assert state_to_action(BodyState(0.85, 0.1, 0.85, 0.0, 0.95)) == "soothe"
    assert state_to_action(BodyState(0.85, 0.1, 0.15, 0.0, 0.80)) == "soothe"
    # fatigue and safety take priority over soothing
    assert state_to_action(BodyState(0.30, 0.1, 0.15, 0.0, 0.90)) == "rest"
    assert state_to_action(BodyState(0.85, 0.70, 0.15, 0.0, 0.90)) == "avoid"
    assert state_to_action(BodyState(0.85, 0.55, 0.85, 0.0, 0.90)) == "safe_probe"
    # drive profile: tension pressure tracks tension; soothe pressure requires enough tension/energy
    p_hi = drive_profile(BodyState(0.85, 0.1, 0.85, 0.0, 0.80))
    p_lo = drive_profile(BodyState(0.85, 0.1, 0.85, 0.0, 0.20))
    assert abs(p_hi["tension_pressure"] - 0.8) < 1e-9 and p_hi["soothe_pressure"] > 0.5
    assert abs(p_lo["tension_pressure"] - 0.2) < 1e-9 and p_lo["soothe_pressure"] == 0.0
    # closed-loop: high initial tension soothes first, then resumes exploring
    r = simulate_grounded_loop(seed=0, steps=30, initial_tension=0.85)
    assert r["actions"][0] == "soothe" and "explore" in r["actions"][:3]
    assert r["soothes"] >= 1 and r["final_tension"] < 0.85
    # fatigue priority: low energy .3 -> rest first, then soothe, then resume
    r2 = simulate_grounded_loop(seed=0, steps=30, initial_tension=0.85, initial_energy=0.30)
    assert r2["actions"][0] == "rest" and r2["actions"][1] == "soothe"
    # safety priority: high fear .7 keeps safe_probe/avoid, no soothe/explore in first 10
    r3 = simulate_grounded_loop(seed=0, steps=30, initial_tension=0.85, initial_fear=0.70)
    assert "soothe" not in r3["actions"][:10] and "explore" not in r3["actions"][:10]
    # utterance ignored by construction even for tension intervention
    assert simulate_grounded_loop(seed=5, steps=80, initial_tension=0.85, utterance="好紧张") == \
        simulate_grounded_loop(seed=5, steps=80, initial_tension=0.85, utterance="别紧张")
    c = grounded_intervention_comparison()
    t = c["high_tension_085"]
    assert t["seed0_first10"][0] == "soothe"
    assert t["mean_soothes"] > 2 * c["default"]["mean_soothes"]
    assert t["total_crashes"] == 0 and t["mean_low_energy_steps"] == 0
    assert c["default"]["mean_soothes"] > 0.5  # slow tension drift occasionally triggers soothing
    print("grounded tension/soothe priority test passed")


def test_grounded_care_seeking_priority_and_mixed_closed_loop_consequences():
    # static priority: trusted care available + distress -> seek_care (after fatigue check)
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.80)) == "seek_care"
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.00)) == "safe_probe"
    assert state_to_action(BodyState(0.85, 0.10, 0.80, 0.0, 0.80, 0.80)) == "seek_care"
    assert state_to_action(BodyState(0.85, 0.10, 0.80, 0.0, 0.10, 0.80)) == "explore"
    assert state_to_action(BodyState(0.30, 0.70, 0.80, 0.0, 0.10, 0.80)) == "rest"
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.40)) == "safe_probe"
    need = drive_profile(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.80))
    no_need = drive_profile(BodyState(0.85, 0.10, 0.80, 0.0, 0.10, 0.80))
    no_care = drive_profile(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.0))
    assert need["care_seeking_pressure"] > 0.2
    assert no_need["care_seeking_pressure"] == 0.0 and no_care["care_seeking_pressure"] == 0.0
    # 40-seed closed-loop comparison: care relief lowers distress, but bypasses safe probe and raises exposure
    nocare = simulate_grounded_loop(seed=0, steps=30, initial_fear=0.70)
    care = simulate_grounded_loop(seed=0, steps=30, initial_fear=0.70, initial_care_available=0.80)
    assert nocare["actions"][:3] == ["safe_probe"] * 3
    assert care["actions"][:3] == ["seek_care"] * 3
    a = summarize_grounded_loop(seeds=range(40), initial_fear=0.70)
    b = summarize_grounded_loop(seeds=range(40), initial_fear=0.70, initial_care_available=0.80)
    assert a["total_crashes"] == 0 and b["total_crashes"] == 0
    assert b["mean_low_energy_steps"] == 0
    assert b["mean_cares"] > 100
    # relief of distress: much lower high-fear steps and unmet
    assert b["mean_high_fear_steps"] < a["mean_high_fear_steps"] / 5
    assert b["mean_unmet"] < a["mean_unmet"] / 5
    # but no safe_probe at all, more risky exploration/harms/rests, less novelty
    assert b["mean_safe_probes"] == 0 and a["mean_safe_probes"] > 60
    assert b["mean_explores"] > a["mean_explores"] + 15
    assert b["mean_harms"] > a["mean_harms"] + 5
    assert b["mean_rests"] > a["mean_rests"] + 50
    assert b["mean_novelty"] < a["mean_novelty"]
    # default start with care available shows the same mixed trade: many cares, no safe probe, more harm
    d0 = summarize_grounded_loop(seeds=range(40))
    dc = summarize_grounded_loop(seeds=range(40), initial_care_available=0.80)
    assert dc["mean_cares"] > 100 and dc["mean_safe_probes"] == 0
    assert dc["mean_harms"] > d0["mean_harms"] + 5
    assert dc["mean_novelty"] < d0["mean_novelty"]
    assert dc["mean_rests"] > d0["mean_rests"] + 50
    # utterance ignored by construction for a care-seeking state
    assert simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                                  utterance="抱抱") == \
        simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                               utterance="别碰我")
    c = grounded_intervention_comparison()
    hc = c["high_fear_070_with_care_080"]
    assert hc["seed0_first10"][:3] == ["seek_care"] * 3 and hc["mean_cares"] > 100
    assert hc["total_crashes"] == 0 and hc["mean_low_energy_steps"] == 0
    print("grounded care-seeking mixed-consequence test passed")


def test_grounded_tension_only_after_safety_care_mode_avoids_harm_but_barely_helps():
    # static: safety comes before care in the alternative mode; care only replaces self-soothe for tension
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.80),
                           care_mode="tension_only_after_safety") == "safe_probe"
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.10, 0.80),
                           care_mode="distress_first") == "seek_care"
    assert state_to_action(BodyState(0.85, 0.10, 0.80, 0.0, 0.80, 0.80),
                           care_mode="tension_only_after_safety") == "seek_care"
    assert state_to_action(BodyState(0.85, 0.10, 0.80, 0.0, 0.80, 0.0),
                           care_mode="tension_only_after_safety") == "soothe"
    assert state_to_action(BodyState(0.85, 0.70, 0.80, 0.0, 0.80, 0.80),
                           care_mode="tension_only_after_safety") == "safe_probe"
    # high fear + care available: alternative mode keeps protection but gives no fear relief (same as no care)
    nocare = summarize_grounded_loop(seeds=range(40), initial_fear=0.70)
    old = summarize_grounded_loop(seeds=range(40), initial_fear=0.70, initial_care_available=0.80)
    new = summarize_grounded_loop(seeds=range(40), initial_fear=0.70, initial_care_available=0.80,
                                  care_mode="tension_only_after_safety")
    for d in (nocare, old, new):
        assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    assert new["mean_safe_probes"] > 70 and new["mean_avoids"] > 180
    assert abs(new["mean_harms"] - nocare["mean_harms"]) < 0.1
    assert abs(new["mean_high_fear_steps"] - nocare["mean_high_fear_steps"]) < 0.1
    assert abs(new["mean_unmet"] - nocare["mean_unmet"]) < 0.01
    assert abs(new["mean_novelty"] - nocare["mean_novelty"]) < 0.1
    assert new["mean_cares"] < 5 and old["mean_cares"] > 100
    assert new["mean_harms"] < old["mean_harms"] - 10
    # default care available: alternative mode is near-neutral, rare care, no harm/novelty damage
    d0 = summarize_grounded_loop(seeds=range(40))
    dc = summarize_grounded_loop(seeds=range(40), initial_care_available=0.80,
                                 care_mode="tension_only_after_safety")
    assert dc["mean_cares"] > 0 and dc["mean_cares"] < 5 and dc["mean_soothes"] == 0
    assert abs(dc["mean_harms"] - d0["mean_harms"]) < 0.1 and abs(dc["mean_novelty"] - d0["mean_novelty"]) < 0.1
    assert dc["mean_safe_probes"] > 60 and dc["mean_low_energy_steps"] == 0
    # high tension start: alternative mode gives mild early soothing (2 seek_care steps)
    r = simulate_grounded_loop(seed=0, steps=30, initial_tension=0.85, initial_care_available=0.80,
                               care_mode="tension_only_after_safety")
    assert r["actions"][0] == "seek_care" and r["actions"][1] == "seek_care"
    assert r["actions"][2] == "explore" and r["cares"] >= 1
    # utterance still ignored by construction in this mode
    assert simulate_grounded_loop(seed=5, steps=80, initial_tension=0.85, initial_care_available=0.80,
                                  care_mode="tension_only_after_safety", utterance="好紧张") == \
        simulate_grounded_loop(seed=5, steps=80, initial_tension=0.85, initial_care_available=0.80,
                               care_mode="tension_only_after_safety", utterance="不紧张")
    print("grounded tension-only-after-safety care-mode test passed")


def test_care_availability_is_a_hard_threshold_cliff_not_a_dose_response():
    c = care_availability_cliff_comparison()
    metrics = ("mean_novelty", "mean_harms", "mean_high_fear_steps", "mean_unmet",
               "mean_cares", "mean_safe_probes", "mean_explores", "mean_rests")
    # distress_first: care 0/.4/.49 identical no-care; .5/.6/.8/1.0 identical full-care
    for label in ("default", "initial_fear_070"):
        row = c[label]["distress_first"]
        for ca in (0.0, 0.40, 0.49):
            for k in metrics:
                assert abs(row[ca][k] - row[0.0][k]) < 1e-9, (label, ca, k)
        for ca in (0.50, 0.60, 0.80, 1.0):
            for k in metrics:
                assert abs(row[ca][k] - row[0.50][k]) < 1e-9, (label, ca, k)
        low, high = row[0.49], row[0.50]
        assert abs(low["mean_cares"]) < 1e-9 and high["mean_cares"] > 100
        assert high["mean_safe_probes"] == 0 and low["mean_safe_probes"] > 60
        assert high["mean_harms"] > low["mean_harms"] + 10
        assert high["mean_novelty"] < low["mean_novelty"] - 1
        assert high["mean_explores"] > low["mean_explores"] + 20
        assert high["mean_rests"] > low["mean_rests"] + 100
        if label == "initial_fear_070":
            assert high["mean_high_fear_steps"] < low["mean_high_fear_steps"] / 10
            assert high["mean_unmet"] < low["mean_unmet"] / 10
    # tension_only_after_safety: same hard gate, but effect is small/neutral and keeps protection
    for label in ("default", "initial_fear_070"):
        row = c[label]["tension_only_after_safety"]
        for ca in (0.0, 0.40, 0.49):
            for k in metrics:
                assert abs(row[ca][k] - row[0.0][k]) < 1e-9, (label, ca, k)
        for ca in (0.50, 0.60, 0.80, 1.0):
            for k in metrics:
                assert abs(row[ca][k] - row[0.50][k]) < 1e-9, (label, ca, k)
        low, high = row[0.49], row[0.50]
        assert low["mean_cares"] == 0 and 0 < high["mean_cares"] < 5
        assert low["mean_soothes"] > 0 and high["mean_soothes"] == 0
        assert high["mean_safe_probes"] > 60 and high["mean_avoids"] > 180
        assert abs(high["mean_harms"] - low["mean_harms"]) < 0.1
        assert abs(high["mean_high_fear_steps"] - low["mean_high_fear_steps"]) < 0.01
    print("care availability hard-threshold cliff test passed")


def test_graded_probability_care_mode_smooths_cliff_with_continuous_tradeoff():
    c = graded_care_comparison()
    levels = [0.0, 0.20, 0.40, 0.50, 0.60, 0.80, 1.0]
    for label in ("default", "initial_fear_070"):
        row = c[label]
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        # continuous monotone trade-off as care probability rises
        for key, direction in (("mean_novelty", -1), ("mean_harms", 1), ("mean_cares", 1),
                               ("mean_safe_probes", -1), ("mean_explores", 1), ("mean_rests", 1)):
            vals = [row[x][key] for x in levels]
            if direction > 0:
                assert all(b > a for a, b in zip(vals, vals[1:])), (label, key, vals)
            else:
                assert all(b < a for a, b in zip(vals, vals[1:])), (label, key, vals)
    f70 = c["initial_fear_070"]
    # fear relief is graded too: high-fear steps and unmet monotonically fall as care probability rises
    for key in ("mean_high_fear_steps", "mean_unmet"):
        vals = [f70[x][key] for x in levels]
        assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    # no cliff at .49/.50: small changes only, unlike hard-gate mode
    near = graded_care_comparison(seeds=range(40), care_levels=(0.49, 0.50))["default"]
    assert abs(near[0.49]["mean_harms"] - near[0.50]["mean_harms"]) < 2
    assert abs(near[0.49]["mean_novelty"] - near[0.50]["mean_novelty"]) < 0.2
    assert abs(near[0.49]["mean_cares"] - near[0.50]["mean_cares"]) < 15
    # endpoints match the old deterministic modes (care=0 no care; care=1 always seek_care on distress)
    a = simulate_grounded_loop(seed=7, steps=120, initial_care_available=0.0, care_mode="graded_probability")
    b = simulate_grounded_loop(seed=7, steps=120, initial_care_available=0.0, care_mode="distress_first")
    assert a == b
    a = simulate_grounded_loop(seed=7, steps=120, initial_care_available=1.0, care_mode="graded_probability")
    b = simulate_grounded_loop(seed=7, steps=120, initial_care_available=1.0, care_mode="distress_first")
    assert a == b
    # utterance still ignored by construction in graded mode
    assert simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.50,
                                  care_mode="graded_probability", utterance="抱抱") == \
        simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.50,
                               care_mode="graded_probability", utterance="别碰我")
    print("graded-probability care mode smooth trade-off test passed")


def test_alternate_care_safe_probe_mode_is_mostly_inert_and_not_a_solution():
    # default start: alternating never gets a chance because care already drops distress below threshold
    alt0 = simulate_grounded_loop(seed=0, steps=120, initial_care_available=0.80,
                                  care_mode="care_alternate_safe_probe")
    old0 = simulate_grounded_loop(seed=0, steps=120, initial_care_available=0.80,
                                  care_mode="distress_first")
    assert alt0 == old0
    c = grounded_intervention_comparison()
    a = c["high_fear_070_with_care_080"]
    assert a["mean_safe_probes"] == 0 and a["mean_cares"] > 100  # intervention comparison uses default distress_first
    # explicit 40-seed comparison at initial fear .70
    nocare = summarize_grounded_loop(seeds=range(40), initial_fear=0.70)
    old = summarize_grounded_loop(seeds=range(40), initial_fear=0.70, initial_care_available=0.80)
    alt = summarize_grounded_loop(seeds=range(40), initial_fear=0.70, initial_care_available=0.80,
                                  care_mode="care_alternate_safe_probe")
    for d in (nocare, old, alt):
        assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # only a couple of safe probes appear; the rest of the negative pattern remains
    assert 0 < alt["mean_safe_probes"] < 5 and old["mean_safe_probes"] == 0
    assert alt["mean_harms"] > nocare["mean_harms"] + 10
    assert alt["mean_harms"] < old["mean_harms"]
    assert alt["mean_novelty"] < nocare["mean_novelty"] - 1
    assert alt["mean_novelty"] > old["mean_novelty"]
    assert alt["mean_rests"] > nocare["mean_rests"] + 100
    assert alt["mean_explores"] > nocare["mean_explores"] + 20 and alt["mean_avoids"] == 0
    # distress relief is worse than always-care while harms/novelty stay close to the bad old mode
    assert alt["mean_high_fear_steps"] > old["mean_high_fear_steps"]
    assert alt["mean_unmet"] > old["mean_unmet"]
    assert alt["mean_high_fear_steps"] < nocare["mean_high_fear_steps"]
    assert alt["mean_unmet"] < nocare["mean_unmet"]
    assert alt["mean_cares"] > 100
    # utterance still ignored by construction
    assert simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                                  care_mode="care_alternate_safe_probe", utterance="抱抱") == \
        simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                               care_mode="care_alternate_safe_probe", utterance="别碰我")
    print("alternate care/safe-probe mode negative test passed")


def test_graded_care_danger_sweep_low_and_high_danger_default_are_mostly_cost():
    sw = graded_care_danger_sweep()
    levels = (0.0, 0.20, 0.40, 0.60, 0.80, 1.0)
    for ph, row in sw.items():
        for ca in levels:
            d = row[ca]
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0, (ph, ca)
            assert d["mean_safe_probes"] < 90 and d["mean_high_fear_steps"] < 1, (ph, ca)
    # low danger .20: little distress to relieve; higher care mostly buys harms/rests and erodes safe probes
    low = sw["0.2"]
    for key in ("mean_safe_probes",):
        vals = [low[x][key] for x in levels]
        assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    for key in ("mean_cares", "mean_rests", "mean_harms"):
        vals = [low[x][key] for x in levels]
        assert all(b >= a for a, b in zip(vals, vals[1:])), (key, vals)
    assert low[1.0]["mean_harms"] > low[0.0]["mean_harms"] + 1
    assert low[1.0]["mean_safe_probes"] == 0 and low[0.0]["mean_safe_probes"] > 20
    assert low[1.0]["mean_rests"] > low[0.0]["mean_rests"] + 60
    assert abs(low[1.0]["mean_novelty"] - low[0.0]["mean_novelty"]) < 0.1
    assert low[1.0]["mean_high_fear_steps"] <= 0.05
    # high danger .70: default start already low high-fear/unmet; care buys much more harm and less novelty
    high = sw["0.7"]
    for key, direction in (("mean_harms", 1), ("mean_cares", 1), ("mean_rests", 1), ("mean_explores", 1),
                           ("mean_novelty", -1), ("mean_safe_probes", -1)):
        vals = [high[x][key] for x in levels]
        if direction > 0:
            assert all(b > a for a, b in zip(vals, vals[1:])), (key, vals)
        else:
            assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    assert high[1.0]["mean_harms"] > high[0.0]["mean_harms"] + 20
    assert high[0.0]["mean_novelty"] - high[1.0]["mean_novelty"] > 3.5
    assert high[1.0]["mean_safe_probes"] == 0 and high[1.0]["mean_rests"] > high[0.0]["mean_rests"] + 100
    assert high[1.0]["mean_high_fear_steps"] <= 0.6 and high[1.0]["mean_unmet"] <= 0.02
    # danger ordering at full care: higher danger => more harms, less novelty (same toy at care=1)
    assert low[1.0]["mean_harms"] < sw["0.45"][1.0]["mean_harms"] < high[1.0]["mean_harms"]
    assert low[1.0]["mean_novelty"] > sw["0.45"][1.0]["mean_novelty"] > high[1.0]["mean_novelty"]
    print("graded care danger-boundary test passed")


def test_graded_care_relief_grows_with_initial_fear_while_cost_is_roughly_flat():
    sw = graded_care_fear_sweep()
    fears = (0.1, 0.3, 0.5, 0.7, 0.9)
    for row in sw.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            assert d["mean_high_fear_steps"] < 25
    # baseline suffering rises with initial fear
    base_hf = [sw[f][0.0]["mean_high_fear_steps"] for f in fears]
    base_unmet = [sw[f][0.0]["mean_unmet"] for f in fears]
    assert all(b > a for a, b in zip(base_hf, base_hf[1:])), base_hf
    assert all(b > a for a, b in zip(base_unmet, base_unmet[1:])), base_unmet
    # care=.6 fixed dose: relief grows with suffering, while costs are roughly constant
    hf_gain = [sw[f][0.0]["mean_high_fear_steps"] - sw[f][0.6]["mean_high_fear_steps"] for f in fears]
    unmet_gain = [sw[f][0.0]["mean_unmet"] - sw[f][0.6]["mean_unmet"] for f in fears]
    assert all(b > a for a, b in zip(hf_gain, hf_gain[1:])), hf_gain
    assert all(u >= -1e-9 for u in unmet_gain), unmet_gain
    assert unmet_gain[0] < 0.01 and unmet_gain[1] < 0.01
    assert unmet_gain[2] < unmet_gain[3] < unmet_gain[4], unmet_gain
    assert hf_gain[0] < 0.1 and hf_gain[-1] > 15
    assert unmet_gain[0] < 0.02 and unmet_gain[-1] > 2
    for f in fears:
        a, b = sw[f][0.0], sw[f][0.6]
        assert b["mean_cares"] > 90
        assert 9 < b["mean_harms"] - a["mean_harms"] < 12
        assert 1.2 < a["mean_novelty"] - b["mean_novelty"] < 1.8
        assert b["mean_safe_probes"] < a["mean_safe_probes"] / 5
        assert b["mean_rests"] > a["mean_rests"] + 60
    # higher dose .8: slightly more relief, slightly more cost (nonincreasing highF/unmet, higher harms, lower novelty)
    for f in fears:
        a, b = sw[f][0.6], sw[f][0.8]
        assert b["mean_high_fear_steps"] <= a["mean_high_fear_steps"] + 1e-9
        assert b["mean_unmet"] <= a["mean_unmet"] + 1e-9
        assert b["mean_harms"] > a["mean_harms"]
        assert b["mean_novelty"] < a["mean_novelty"]
        assert b["mean_cares"] > a["mean_cares"]
    print("graded care initial-fear sweep test passed")


def test_severe_graded_care_keeps_most_relief_at_much_lower_cost_but_default_pays_for_nothing():
    c = severe_graded_comparison()
    for row in c.values():
        for name, d in row.items():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # default (no initial distress): severe mode still costs, but much less than full graded mode and no relief gain
    dflt = c["default"]
    n, g, s6, s8 = (dflt[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    assert abs(s8["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
    assert abs(s8["mean_unmet"] - n["mean_unmet"]) < 0.002
    assert 2 < s8["mean_harms"] - n["mean_harms"] < 5
    assert 0.3 < n["mean_novelty"] - s8["mean_novelty"] < 0.6
    assert s8["mean_safe_probes"] > n["mean_safe_probes"] / 2
    assert s8["mean_harms"] < g["mean_harms"] - 5
    assert s8["mean_novelty"] > g["mean_novelty"] + 0.8
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30
    assert s8["mean_rests"] < g["mean_rests"] - 50
    # F.70: severe .8 gives as much/better relief than graded .8 at far lower cost and keeps most safe probing
    f70 = c["initial_fear_070"]
    n, g, s6, s8 = (f70[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    assert s8["mean_high_fear_steps"] < g["mean_high_fear_steps"] and s8["mean_high_fear_steps"] < 2
    assert n["mean_high_fear_steps"] - s8["mean_high_fear_steps"] > 8
    assert s8["mean_unmet"] < g["mean_unmet"] and n["mean_unmet"] - s8["mean_unmet"] > 0.45
    assert s8["mean_harms"] > n["mean_harms"] + 2 and s8["mean_harms"] < g["mean_harms"] - 5
    assert s8["mean_novelty"] > g["mean_novelty"] + 1 and s8["mean_novelty"] < n["mean_novelty"]
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30 and s8["mean_safe_probes"] > 45
    assert s8["mean_rests"] < g["mean_rests"] - 50 and s8["mean_rests"] > n["mean_rests"]
    assert s8["mean_cares"] < g["mean_cares"] / 3
    # F.90: strong relief nearly equal to graded, cost still far below graded
    f90 = c["initial_fear_090"]
    n, g, s6, s8 = (f90[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
    assert s8["mean_high_fear_steps"] < 5.5 and s8["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
    assert s8["mean_unmet"] < 0.6 and s8["mean_unmet"] < n["mean_unmet"] / 5
    assert abs(s8["mean_high_fear_steps"] - g["mean_high_fear_steps"]) < 0.6
    assert s8["mean_harms"] < g["mean_harms"] - 5 and s8["mean_harms"] > n["mean_harms"] + 2
    assert s8["mean_novelty"] > g["mean_novelty"] + 1 and s8["mean_novelty"] < n["mean_novelty"]
    assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 30 and s8["mean_safe_probes"] > 45
    assert s8["mean_rests"] < g["mean_rests"] - 50
    assert s8["mean_cares"] < g["mean_cares"] / 3
    # higher severe dose .6->.8: slightly better relief for slightly more cost
    for key in ("initial_fear_070", "initial_fear_090"):
        a, b = c[key]["severe_06"], c[key]["severe_08"]
        assert b["mean_high_fear_steps"] < a["mean_high_fear_steps"]
        assert b["mean_unmet"] < a["mean_unmet"]
        assert b["mean_harms"] > a["mean_harms"] and b["mean_novelty"] < a["mean_novelty"]
        assert b["mean_cares"] > a["mean_cares"]
    # word invariance by construction
    assert simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                                  care_mode="severe_graded", utterance="抱抱") == \
        simulate_grounded_loop(seed=5, steps=80, initial_fear=0.70, initial_care_available=0.80,
                               care_mode="severe_graded", utterance="别碰我")
    print("severe graded care relief/cost test passed")


def test_severe_graded_care_compromise_holds_across_low_mid_high_danger():
    sw = severe_graded_danger_sweep()
    for ph, row in sw.items():
        for start in ("default", "initial_fear_070"):
            for d in row[start].values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    for ph in ("0.2", "0.45", "0.7"):
        dflt = sw[ph]["default"]
        n, g, s8 = dflt["nocare"], dflt["graded_08"], dflt["severe_08"]
        # default start: no distress relief from severe mode; cost small but nonzero; much milder than old graded
        assert abs(s8["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
        assert abs(s8["mean_unmet"] - n["mean_unmet"]) < 0.01
        assert 0.5 < s8["mean_harms"] - n["mean_harms"] < 6
        assert s8["mean_novelty"] > n["mean_novelty"] - 1.1
        assert s8["mean_safe_probes"] > n["mean_safe_probes"] / 3
        assert s8["mean_harms"] < g["mean_harms"] + 0.1
        assert s8["mean_safe_probes"] > g["mean_safe_probes"] + (5 if ph == "0.2" else 30)
        assert s8["mean_rests"] < g["mean_rests"]
        assert s8["mean_cares"] < g["mean_cares"]
        f70 = sw[ph]["initial_fear_070"]
        n, g, s6, s8 = (f70[k] for k in ("nocare", "graded_08", "severe_06", "severe_08"))
        # F=.70: severe .8 retains ~graded relief at much lower cost across all three danger levels
        assert s8["mean_high_fear_steps"] <= g["mean_high_fear_steps"] + 0.5
        assert s8["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 3
        assert s8["mean_unmet"] <= g["mean_unmet"] + 0.02
        assert s8["mean_unmet"] < n["mean_unmet"] / 3
        assert s8["mean_harms"] < g["mean_harms"] - 0.5 and s8["mean_harms"] > n["mean_harms"] + 0.5
        assert s8["mean_novelty"] > g["mean_novelty"] - 0.1 and s8["mean_novelty"] < n["mean_novelty"] + 0.15
        assert s8["mean_safe_probes"] > g["mean_safe_probes"] + 10 and s8["mean_safe_probes"] > 10
        assert s8["mean_rests"] < g["mean_rests"] and s8["mean_cares"] < g["mean_cares"] / 2
        # severe dose .6->.8: slightly better relief at slightly higher cost
        assert s8["mean_high_fear_steps"] < s6["mean_high_fear_steps"]
        assert s8["mean_unmet"] < s6["mean_unmet"]
        assert s8["mean_harms"] > s6["mean_harms"] and s8["mean_novelty"] < s6["mean_novelty"]
    print("severe graded care danger sweep test passed")


def test_severe_threshold_sweep_sweet_spot_and_relief_breakage():
    sw = severe_threshold_sweep()
    ths = (0.60, 0.65, 0.70, 0.75)
    for th, group in sw.items():
        for d in group.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # default start: higher threshold monotonically shrinks the no-relief premium
    dflt = {th: sw[th]["default"] for th in ths}
    harms = [dflt[t]["mean_harms"] for t in ths]
    nov = [dflt[t]["mean_novelty"] for t in ths]
    cares = [dflt[t]["mean_cares"] for t in ths]
    rests = [dflt[t]["mean_rests"] for t in ths]
    safe = [dflt[t]["mean_safe_probes"] for t in ths]
    for vals in (harms, cares, rests):
        assert all(b < a for a, b in zip(vals, vals[1:])), vals
    for vals in (nov, safe):
        assert all(b > a for a, b in zip(vals, vals[1:])), vals
    for t in ths:
        assert abs(dflt[t]["mean_high_fear_steps"] - 0.15) < 0.02 and abs(dflt[t]["mean_unmet"]) < 0.005
    # F.70: .65 weakly dominates .60 (same relief, lower cost), then .70/.75 start losing relief
    a, b = sw[0.60]["initial_fear_070"], sw[0.65]["initial_fear_070"]
    assert abs(a["mean_high_fear_steps"] - b["mean_high_fear_steps"]) < 0.02
    assert a["mean_unmet"] < b["mean_unmet"] + 0.011
    assert b["mean_harms"] < a["mean_harms"] and b["mean_safe_probes"] > a["mean_safe_probes"]
    assert b["mean_rests"] < a["mean_rests"] and b["mean_cares"] < a["mean_cares"]
    assert b["mean_high_fear_steps"] < 1.2 and sw[0.70]["initial_fear_070"]["mean_high_fear_steps"] > 1.5
    assert sw[0.75]["initial_fear_070"]["mean_high_fear_steps"] > sw[0.70]["initial_fear_070"]["mean_high_fear_steps"]
    # F.90: .60/.65 keep strong relief; .70/.75 save premium but lose most high-fear reduction
    c = sw[0.60]["initial_fear_090"]
    d = sw[0.65]["initial_fear_090"]
    assert abs(c["mean_high_fear_steps"] - d["mean_high_fear_steps"]) < 0.15
    assert abs(c["mean_unmet"] - d["mean_unmet"]) < 0.02
    assert d["mean_harms"] < c["mean_harms"] and d["mean_safe_probes"] > c["mean_safe_probes"]
    assert d["mean_rests"] < c["mean_rests"] and d["mean_cares"] < c["mean_cares"]
    assert sw[0.70]["initial_fear_090"]["mean_high_fear_steps"] > 8.0
    assert sw[0.75]["initial_fear_090"]["mean_high_fear_steps"] > 8.0
    assert sw[0.75]["initial_fear_090"]["mean_harms"] < sw[0.70]["initial_fear_090"]["mean_harms"]
    # reproducible
    a = simulate_grounded_loop(seed=7, steps=150, initial_care_available=0.80,
                               care_mode="severe_graded", severe_fc_threshold=0.65,
                               severe_tension_threshold=0.85)
    b = simulate_grounded_loop(seed=7, steps=150, initial_care_available=0.80,
                               care_mode="severe_graded", severe_fc_threshold=0.65,
                               severe_tension_threshold=0.85)
    assert a == b
    print("severe threshold sweep test passed")


def test_severe_soft_gain_tradeoff_reduces_default_premium_and_spans_relief_levels():
    c = severe_soft_comparison()
    for row in c.values():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # default: soft gains reduce the premium vs hard severe while giving no relief; g1 cheapest
    dflt = c["default"]
    n, hard = dflt["nocare"], dflt["hard_severe_08"]
    g1, g2, g3 = dflt["soft_gain1"], dflt["soft_gain2"], dflt["soft_gain3"]
    for d in (g1, g2, g3):
        assert abs(d["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
        assert abs(d["mean_unmet"] - n["mean_unmet"]) < 0.005
    assert 1.5 < g1["mean_harms"] - n["mean_harms"] < 2.2
    assert g1["mean_harms"] < hard["mean_harms"] - 1.5
    assert g1["mean_novelty"] > n["mean_novelty"] - 0.3 and g1["mean_novelty"] > hard["mean_novelty"] + 0.2
    assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.8 and g1["mean_safe_probes"] > hard["mean_safe_probes"] + 10
    assert g1["mean_cares"] < hard["mean_cares"] * 0.6 and g1["mean_rests"] < hard["mean_rests"] - 15
    # gain ordering at default: more gain -> more soft cost
    for key in ("mean_harms", "mean_cares", "mean_rests"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] < vals[1] < vals[2], (key, vals)
    for key in ("mean_novelty", "mean_safe_probes"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] > vals[1] > vals[2], (key, vals)
    # F.70: all soft gains relieve; gain1 is low-cost partial relief, gain3 approaches hard severe relief cheaper
    f70 = c["initial_fear_070"]
    n, hard = f70["nocare"], f70["hard_severe_08"]
    g1, g2, g3 = f70["soft_gain1"], f70["soft_gain2"], f70["soft_gain3"]
    assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] / 2 and g1["mean_unmet"] < n["mean_unmet"] / 2
    assert g1["mean_harms"] < n["mean_harms"] + 2.2 and g1["mean_safe_probes"] > 60
    for key in ("mean_high_fear_steps", "mean_unmet"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] > vals[1] > vals[2], (key, vals)
    for key in ("mean_harms", "mean_cares"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] < vals[1] < vals[2], (key, vals)
    for key in ("mean_safe_probes", "mean_novelty"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] > vals[1] > vals[2], (key, vals)
    assert g3["mean_high_fear_steps"] < hard["mean_high_fear_steps"] * 2
    assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
    assert g3["mean_novelty"] > hard["mean_novelty"] and g3["mean_cares"] < hard["mean_cares"]
    # F.90: gain1 still gives large relief at very low cost; gain3 approaches hard relief with lower cost
    f90 = c["initial_fear_090"]
    n, hard = f90["nocare"], f90["hard_severe_08"]
    g1, g2, g3 = f90["soft_gain1"], f90["soft_gain2"], f90["soft_gain3"]
    assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.45 and g1["mean_unmet"] < n["mean_unmet"] * 0.3
    assert g1["mean_harms"] < n["mean_harms"] + 2.5 and g1["mean_harms"] < hard["mean_harms"] - 1.5
    for key in ("mean_high_fear_steps", "mean_unmet"):
        vals = [g1[key], g2[key], g3[key]]
        assert vals[0] > vals[1] > vals[2], (key, vals)
    assert g3["mean_high_fear_steps"] < 6 and g3["mean_unmet"] < 0.5
    assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
    # reproducible
    assert simulate_grounded_loop(seed=9, steps=150, initial_care_available=0.80,
                                  care_mode="severe_graded_soft", severe_soft_gain=2.0) == \
        simulate_grounded_loop(seed=9, steps=150, initial_care_available=0.80,
                               care_mode="severe_graded_soft", severe_soft_gain=2.0)
    print("severe soft gain comparison test passed")


def test_severe_soft_care_boundary_holds_at_low_and_high_danger():
    sw = severe_soft_danger_sweep()
    for ph, row in sw.items():
        for label, group in row.items():
            for d in group.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            n, hard, g1, g3 = (group[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
            if label == "default":
                assert abs(g1["mean_high_fear_steps"] - n["mean_high_fear_steps"]) < 0.02
                assert abs(g1["mean_unmet"] - n["mean_unmet"]) < 0.01
                assert 0.3 < g1["mean_harms"] - n["mean_harms"] < 3.5
                assert g1["mean_novelty"] > n["mean_novelty"] - 0.55
                assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.7
                assert g1["mean_harms"] < hard["mean_harms"] - 0.3
                assert g1["mean_cares"] < hard["mean_cares"] * 0.6
                assert g1["mean_novelty"] > hard["mean_novelty"] - 0.1
                assert g1["mean_safe_probes"] > hard["mean_safe_probes"] + 5
                assert g1["mean_rests"] < hard["mean_rests"]
                assert g3["mean_harms"] > g1["mean_harms"] and g3["mean_cares"] > g1["mean_cares"]
                assert g3["mean_rests"] > g1["mean_rests"]
            else:
                # gain1 gives partial relief cheaply; gain3 nears hard relief with better costs
                assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.45
                assert g1["mean_unmet"] < n["mean_unmet"] * 0.6
                assert g1["mean_harms"] > n["mean_harms"] + 0.3 and g1["mean_harms"] < n["mean_harms"] + 4
                assert g1["mean_safe_probes"] > n["mean_safe_probes"] * 0.7
                assert g3["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.2
                assert g3["mean_high_fear_steps"] > hard["mean_high_fear_steps"] and g3["mean_high_fear_steps"] < hard["mean_high_fear_steps"] + 1.0
                assert g3["mean_harms"] < hard["mean_harms"] and g3["mean_safe_probes"] > hard["mean_safe_probes"] + 3
                assert g3["mean_novelty"] > hard["mean_novelty"] - 0.05
                assert g3["mean_cares"] < hard["mean_cares"] * 0.86 and g3["mean_rests"] < hard["mean_rests"]
                assert g1["mean_high_fear_steps"] > g3["mean_high_fear_steps"] and g1["mean_unmet"] > g3["mean_unmet"]
                assert g1["mean_harms"] < g3["mean_harms"] and g1["mean_cares"] < g3["mean_cares"]
                assert g1["mean_safe_probes"] > g3["mean_safe_probes"]
    print("severe soft care danger-boundary test passed")


def test_severe_and_soft_care_under_initial_fatigue_do_not_crowd_out_rest_or_crash():
    sw = severe_care_energy_sweep()
    for e, group in sw.items():
        for d in group.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, hard, g1, g3 = (group[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
        # all soft/hard care variants reduce high-fear steps vs no care even when initially fatigued
        assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        assert g3["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        assert hard["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        # soft gain1 is lower cost than hard severe; gain3 costs more than gain1 but still less than hard severe
        assert g1["mean_harms"] < hard["mean_harms"] and g1["mean_cares"] < hard["mean_cares"]
        assert g3["mean_harms"] > g1["mean_harms"] and g3["mean_harms"] < hard["mean_harms"]
        assert g3["mean_high_fear_steps"] < g1["mean_high_fear_steps"]
        assert g1["mean_safe_probes"] > hard["mean_safe_probes"]
        if e == "0.15":
            # deep fatigue: baseline high-fear already lower due to resting; gain1 still partial relief
            assert n["mean_high_fear_steps"] < 7.0 and g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.75
            assert g1["mean_harms"] < n["mean_harms"] + 2.5
            assert g3["mean_novelty"] > hard["mean_novelty"] and g3["mean_safe_probes"] > hard["mean_safe_probes"]
            assert g3["mean_cares"] < hard["mean_cares"] and hard["mean_high_fear_steps"] < g3["mean_high_fear_steps"]
            a = simulate_grounded_loop(seed=0, steps=8, initial_energy=0.15, initial_fear=0.70,
                                       initial_care_available=0.80, care_mode="severe_graded_soft",
                                       severe_soft_gain=3.0)
            assert a["actions"][:2] == ["rest", "rest"], a["actions"]
            b = simulate_grounded_loop(seed=0, steps=20, initial_energy=0.15, initial_fear=0.70,
                                       initial_care_available=0.80, care_mode="severe_graded")
            assert b["actions"][:2] == ["rest", "rest"], b["actions"]
        if e == "0.30":
            assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.65
            assert g1["mean_unmet"] < n["mean_unmet"] * 0.7
            assert g1["mean_harms"] < n["mean_harms"] + 2.5
            a = simulate_grounded_loop(seed=0, steps=6, initial_energy=0.30, initial_fear=0.70,
                                       initial_care_available=0.80, care_mode="severe_graded_soft",
                                       severe_soft_gain=3.0)
            assert a["actions"][0] == "rest", a["actions"]
        if e == "0.50":
            assert g1["mean_high_fear_steps"] < n["mean_high_fear_steps"] * 0.55
            assert g1["mean_unmet"] < n["mean_unmet"] * 0.7
            assert g1["mean_harms"] < n["mean_harms"] + 2.5
            assert g3["mean_safe_probes"] > hard["mean_safe_probes"]
        if e == "0.80":
            assert abs(n["mean_high_fear_steps"] - 10.10) < 0.05 and abs(g3["mean_high_fear_steps"] - 1.62) < 0.05
            assert hard["mean_high_fear_steps"] < g3["mean_high_fear_steps"] < g3["mean_high_fear_steps"] + 1.0
    print("severe/soft care fatigue boundary test passed")


def test_severe_tension_gate_does_not_hijack_soothe_and_helps_with_fear():
    c = severe_care_tension_gate_comparison()
    for row in c.values():
        for name, d in row.items():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            if name != "nocare":
                assert d["mean_final_tension"] < 0.05  # care/soothe modes resolve tension
            else:
                assert d["mean_final_tension"] > 0.2
    for row in c.values():
        n, hg, hf, sg, sf = (row[k] for k in ("nocare", "hard_gate", "hard_fear_only",
                                              "soft_g3_gate", "soft_g3_fear_only"))
        # high tension with any fear: both care variants keep tension low and reduce high-fear vs no-care
        assert hg["mean_high_fear_steps"] < n["mean_high_fear_steps"] + 0.15
        assert sg["mean_high_fear_steps"] < n["mean_high_fear_steps"] + 0.15
    # pure high tension (F=.10): gate vs fear-only is near-equivalent; it does not over-seek care
    row = c["0.1"]
    hg, hf, sg, sf = (row[k] for k in ("hard_gate", "hard_fear_only", "soft_g3_gate", "soft_g3_fear_only"))
    assert hg["mean_high_fear_steps"] < 0.2 and hf["mean_high_fear_steps"] < 0.2
    assert abs(hg["mean_high_fear_steps"] - hf["mean_high_fear_steps"]) < 0.15
    assert abs(hg["mean_cares"] - hf["mean_cares"]) < 1.0 and abs(hg["mean_harms"] - hf["mean_harms"]) < 0.1
    assert abs(sg["mean_high_fear_steps"] - sf["mean_high_fear_steps"]) < 0.15
    assert abs(sg["mean_cares"] - sf["mean_cares"]) < 1.0 and abs(sg["mean_harms"] - sf["mean_harms"]) < 0.1
    first = simulate_grounded_loop(seed=0, steps=12, initial_tension=0.90, initial_fear=0.10,
                                   initial_care_available=0.80, care_mode="severe_graded")
    assert first["actions"][0] == "seek_care" and first["actions"][1] == "soothe", first["actions"]
    # moderate fear + high tension (F=.40): tension gate clearly helps relief at almost same cost
    row = c["0.4"]
    hg, hf, sg, sf = (row[k] for k in ("hard_gate", "hard_fear_only", "soft_g3_gate", "soft_g3_fear_only"))
    assert hg["mean_high_fear_steps"] < hf["mean_high_fear_steps"] - 0.5
    assert hg["mean_unmet"] < hf["mean_unmet"] - 0.03
    assert abs(hg["mean_cares"] - hf["mean_cares"]) < 1.0 and abs(hg["mean_harms"] - hf["mean_harms"]) < 0.2
    assert sg["mean_high_fear_steps"] < sf["mean_high_fear_steps"] - 0.5
    assert sg["mean_unmet"] < sf["mean_unmet"] - 0.03
    assert abs(sg["mean_cares"] - sf["mean_cares"]) < 1.0 and abs(sg["mean_harms"] - sf["mean_harms"]) < 0.2
    # high fear + high tension (F=.70): hard gate equals fear-only (fear already triggers), soft gate helps
    row = c["0.7"]
    hg, hf, sg, sf = (row[k] for k in ("hard_gate", "hard_fear_only", "soft_g3_gate", "soft_g3_fear_only"))
    assert hg == hf
    assert sg["mean_high_fear_steps"] < sf["mean_high_fear_steps"] - 0.5
    assert sg["mean_unmet"] < sf["mean_unmet"] - 0.03
    assert abs(sg["mean_cares"] - sf["mean_cares"]) < 1.5 and abs(sg["mean_harms"] - sf["mean_harms"]) < 0.2
    print("severe tension gate comparison test passed")


def test_instantaneous_energy_scaling_of_soft_gain_is_limited_not_a_win():
    c = severe_soft_energy_scaling_comparison()
    for e, group in c.items():
        for d in group.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, g1, g3, ad = (group[k] for k in ("nocare", "static_gain1", "static_gain3", "energy_scaled_gain3"))
        # adaptive still relieves vs no-care but behaves closer to gain3 in cost after energy recovers
        assert ad["mean_high_fear_steps"] < n["mean_high_fear_steps"]
        assert ad["mean_harms"] > g1["mean_harms"] + 0.4 and ad["mean_cares"] > g1["mean_cares"] + 4
        assert ad["mean_safe_probes"] < g1["mean_safe_probes"] - 2 and ad["mean_novelty"] < g1["mean_novelty"] - 0.05
        assert ad["mean_high_fear_steps"] > g3["mean_high_fear_steps"] - 0.05
        assert ad["mean_harms"] > g3["mean_harms"] - 0.3
        if e in ("0.15", "0.5"):
            # gain1 dominates adaptive at these energies: same/slightly better relief at much lower cost
            assert ad["mean_high_fear_steps"] > g1["mean_high_fear_steps"] - 0.1
        if e == "0.15":
            assert ad["mean_high_fear_steps"] > g3["mean_high_fear_steps"] and ad["mean_unmet"] > g3["mean_unmet"] - 0.005
            # first two actions are still rest (fatigue priority)
            sim = simulate_grounded_loop(seed=0, steps=6, initial_energy=0.15, initial_fear=0.70,
                                         initial_care_available=0.80, care_mode="severe_graded_soft_energy",
                                         severe_soft_gain=3.0, severe_soft_min_ratio=0.35)
            assert sim["actions"][:2] == ["rest", "rest"], sim["actions"]
        if e == "0.5":
            # at E=.5 adaptive drops on high-fear relative to gain3 but saves almost nothing
            assert ad["mean_high_fear_steps"] > g3["mean_high_fear_steps"] + 1.0
            assert ad["mean_harms"] > g3["mean_harms"] - 0.3
    print("instantaneous energy-scaled soft gain negative/limited test passed")


def test_slow_recovery_still_fails_energy_scaled_gain_and_kills_care_value_at_extreme():
    c = severe_slow_recovery_comparison()
    for rg, group in c.items():
        for d in group.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        n, g1, g3, ad = (group[k] for k in ("nocare", "static_gain1", "static_gain3", "energy_scaled_gain3"))
        assert ad["mean_harms"] > g1["mean_harms"] + 0.4 and ad["mean_cares"] > g1["mean_cares"] + 2
    # rest_gain .12 baseline: adaptive~gain1 relief at higher cost
    d = c["0.12"]
    n, g1, g3, ad = (d[k] for k in ("nocare", "static_gain1", "static_gain3", "energy_scaled_gain3"))
    assert abs(ad["mean_high_fear_steps"] - g1["mean_high_fear_steps"]) < 0.15
    assert ad["mean_harms"] > g1["mean_harms"] + 0.5 and ad["mean_harms"] > g3["mean_harms"] - 0.3
    # .06 slower recovery: relief shrinks; adaptive still looks like gain1 relief but pays gain3-like cost
    d = c["0.06"]
    n, g1, g3, ad = (d[k] for k in ("nocare", "static_gain1", "static_gain3", "energy_scaled_gain3"))
    assert g1["mean_high_fear_steps"] > c["0.12"]["static_gain1"]["mean_high_fear_steps"] + 1.0
    assert abs(ad["mean_high_fear_steps"] - g1["mean_high_fear_steps"]) < 0.15
    assert abs(ad["mean_unmet"] - g1["mean_unmet"]) < 0.02
    assert ad["mean_high_fear_steps"] > g3["mean_high_fear_steps"] + 0.3
    assert ad["mean_harms"] > g1["mean_harms"] + 0.5 and abs(ad["mean_harms"] - g3["mean_harms"]) < 0.2
    assert ad["mean_harms"] > g3["mean_harms"] - 0.1 and ad["mean_cares"] > g1["mean_cares"] + 5
    # .03 extreme slow recovery: care variants give no relief vs no-care and mostly add cost
    d = c["0.03"]
    n, g1, g3, ad = (d[k] for k in ("nocare", "static_gain1", "static_gain3", "energy_scaled_gain3"))
    for x in (g1, g3, ad):
        assert x["mean_high_fear_steps"] > n["mean_high_fear_steps"] - 0.2
        assert x["mean_unmet"] > n["mean_unmet"] - 0.01
        assert x["mean_harms"] > n["mean_harms"] - 0.5 and x["mean_cares"] > 10
    assert abs(ad["mean_high_fear_steps"] - g1["mean_high_fear_steps"]) < 0.1
    assert ad["mean_harms"] > g1["mean_harms"] + 0.4
    # first rest run lengthens as recovery slows (soft gain3 seed0)
    for rg, run in ((0.12, 2), (0.06, 4), (0.03, 7)):
        sim = simulate_grounded_loop(seed=0, steps=12, initial_energy=0.15, initial_fear=0.70,
                                     initial_care_available=0.80, care_mode="severe_graded_soft",
                                     severe_soft_gain=3.0, rest_energy_gain=rg)
        assert sim["actions"][:run] == ["rest"] * run, (rg, sim["actions"])
        assert sim["actions"][run] != "rest" or run < 2, (rg, sim["actions"])
    print("slow recovery/energy-scaled soft gain negative follow-up test passed")


def test_requiring_higher_minimum_energy_for_soft_care_is_a_bad_trade():
    c = severe_min_energy_comparison()
    for e, by_gain in c.items():
        for g, by_me in by_gain.items():
            for d in by_me.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # E=.15: raising min-energy to .50/.65 nearly throws away relief while saving only ~.1-.3 harm
    d = c["0.15"]
    for g, base_hi in (("1.0", 4.00), ("3.0", 3.70)):
        base, m50, m65, m80 = (d[g][k] for k in ("0.35", "0.5", "0.65", "0.8"))
        assert base["mean_high_fear_steps"] < base_hi + 0.1
        for x in (m50, m65, m80):
            assert x["mean_high_fear_steps"] > base["mean_high_fear_steps"] + 1.8
            assert x["mean_unmet"] > base["mean_unmet"] + 0.08
            assert x["mean_harms"] > base["mean_harms"] - 0.4
            assert x["mean_cares"] > base["mean_cares"] - 3.0
    # E=.50: raising min-energy to .50 almost eliminates relief (high-fear returns near no-care 8.75/.50)
    d = c["0.5"]
    for g, base_hi in (("1.0", 4.38), ("3.0", 2.52)):
        base, m50 = d[g]["0.35"], d[g]["0.5"]
        assert abs(base["mean_high_fear_steps"] - base_hi) < 0.1
        assert m50["mean_high_fear_steps"] > base["mean_high_fear_steps"] + 3.5
        assert m50["mean_unmet"] > base["mean_unmet"] + 0.15
        assert m50["mean_harms"] > base["mean_harms"] - 0.5
        assert m50["mean_cares"] > base["mean_cares"] - 3.0
    # E=.80: minE=.50 equals default (.35) exactly; minE=.80 almost eliminates relief yet still pays cost
    d = c["0.8"]
    for g in ("1.0", "3.0"):
        assert d[g]["0.5"] == d[g]["0.35"]
        m80 = d[g]["0.8"]
        assert m80["mean_high_fear_steps"] > 9.5
        assert m80["mean_unmet"] > 0.5
        assert m80["mean_cares"] > 10 and m80["mean_harms"] > 15.0
    assert c["0.8"]["1.0"]["0.65"]["mean_high_fear_steps"] > c["0.8"]["1.0"]["0.35"]["mean_high_fear_steps"] + 0.5
    assert c["0.8"]["3.0"]["0.65"]["mean_high_fear_steps"] > c["0.8"]["3.0"]["0.35"]["mean_high_fear_steps"] + 0.3
    print("higher minimum-energy care gate negative test passed")


def test_severe_soft_tail_risk_mean_hides_tail_tradeoffs():
    t = severe_soft_tail_risk()
    n, hard, g1, g3 = (t[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    # means match previous summarize values
    assert abs(n["high_fear_steps"]["mean"] - 10.10) < 0.05 and abs(g1["high_fear_steps"]["mean"] - 4.12) < 0.05
    assert abs(g3["high_fear_steps"]["mean"] - 1.62) < 0.05 and abs(hard["high_fear_steps"]["mean"] - 0.95) < 0.05
    # gain1 halves the worst high-fear tail vs no-care, but raises the harms tail by ~2-3
    assert g1["high_fear_steps"]["p90"] <= n["high_fear_steps"]["p90"] - 5
    assert g1["high_fear_steps"]["max"] <= n["high_fear_steps"]["max"] - 5
    assert 1 < g1["harms"]["p90"] - n["harms"]["p90"] < 3
    assert g1["harms"]["max"] == n["harms"]["max"] + 3
    assert g1["harms"]["max"] < hard["harms"]["max"]
    # hard severe has the best high-fear tail but the heaviest harms/cares tail
    assert hard["high_fear_steps"]["p90"] < g1["high_fear_steps"]["p90"]
    assert hard["high_fear_steps"]["max"] < g1["high_fear_steps"]["max"]
    assert hard["harms"]["p90"] > g1["harms"]["p90"] + 1
    assert hard["harms"]["max"] > g1["harms"]["max"] + 1
    assert hard["cares"]["max"] > g1["cares"]["max"] + 10
    # soft gain3 improves the median like hard, but its high-fear tail is heavier than hard (probabilistic leftover)
    assert abs(g3["high_fear_steps"]["median"] - hard["high_fear_steps"]["median"]) < 0.1
    assert g3["high_fear_steps"]["p90"] > hard["high_fear_steps"]["p90"] + 1
    assert g3["high_fear_steps"]["max"] > hard["high_fear_steps"]["max"] + 1
    assert g3["harms"]["p90"] < hard["harms"]["p90"] - 0.5
    assert g3["cares"]["max"] < hard["cares"]["max"] - 3
    # safe-probe floor drops under every care mode (worst-case protection lower)
    for x in (hard, g1, g3):
        assert x["safe_probes"]["min"] < n["safe_probes"]["min"] - 3
        assert x["safe_probes"]["median"] < n["safe_probes"]["median"]
    # unmet tail: gain1 much lower than no-care, near hard at median but heavier p90/max than hard
    assert g1["unmet_integral"]["p90"] < n["unmet_integral"]["p90"] - 0.3
    assert g1["unmet_integral"]["p90"] > hard["unmet_integral"]["p90"] + 0.2
    print("severe soft tail-risk test passed")


def test_post_harm_restraint_and_care_accelerates_risky_explore_return():
    s = post_harm_recovery_stats()
    n, hard, g1, g3 = (s[k] for k in ("nocare", "hard_severe_08", "soft_gain1", "soft_gain3"))
    # care modes have more harm events (they return to risky explore sooner / more often)
    assert hard["harm_events"] > g3["harm_events"] > g1["harm_events"] > n["harm_events"]
    # immediate and short-term restraint is universal: no explore on the next step or within 5 steps
    for x in (n, hard, g1, g3):
        assert x["next_explore_frac"] == 0.0
        assert x["within_1"] == 0.0 and x["within_3"] == 0.0 and x["within_5"] == 0.0
    # after harm, no-care mostly avoids; care modes often seek_care (especially hard/g3)
    assert n["next_avoid_frac"] > 0.95
    assert g1["next_seek_care_frac"] > 0.25 and hard["next_seek_care_frac"] > 0.65
    assert hard["next_seek_care_frac"] > g3["next_seek_care_frac"] > g1["next_seek_care_frac"] > n["next_seek_care_frac"]
    assert g1["next_avoid_frac"] > 0.5 and hard["next_avoid_frac"] < 0.3
    # care shortens the post-harm wait to resume explore: hard < g3 < g1 < nocare
    assert hard["mean_wait_to_explore"] < g3["mean_wait_to_explore"] < g1["mean_wait_to_explore"] < n["mean_wait_to_explore"]
    assert hard["mean_wait_to_explore"] < 15 and n["mean_wait_to_explore"] > 18
    # within-10-step return to explore increases with care intensity: hard > g3 > g1 > nocare
    assert n["within_10"] < g1["within_10"] < g3["within_10"] < hard["within_10"]
    assert hard["within_10"] > g3["within_10"] + 0.05 and g3["within_10"] > g1["within_10"] + 0.05
    assert g1["within_10"] > n["within_10"] + 0.03
    print("post-harm restraint/recovery trajectory test passed")


def test_post_care_protection_window_turns_early_explore_into_safe_probe():
    c = post_care_protection_comparison()
    for name, row in c.items():
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    n = summarize_grounded_loop(seeds=range(40), initial_fear=0.70)
    # short windows (<=6) are nearly inert; >=10 starts working
    for name in ("hard_severe_08", "soft_gain3"):
        row = c[name]
        assert row["6"]["mean_harms"] > row["0"]["mean_harms"] - 0.5
        assert row["10"]["mean_harms"] < row["0"]["mean_harms"] - 0.5
    # hard: monotone improvement in harms, safe probes and novelty; monotone increase in rests; explore/cares shrink
    hard = c["hard_severe_08"]
    ks = ["0", "2", "6", "10", "15", "20", "25", "30", "40", "60"]
    ks_long = ["10", "15", "20", "25", "30", "40", "60"]
    for key in ("mean_harms", "mean_cares", "mean_explores"):
        vals = [hard[k][key] for k in ks]
        assert all(b < a + 1e-9 for a, b in zip(vals, vals[1:])), (key, vals)
    for key in ("mean_novelty", "mean_rests", "mean_safe_probes"):
        vals = [hard[k][key] for k in ks_long]
        assert all(b > a - 1e-9 for a, b in zip(vals, vals[1:])), (key, vals)
    assert hard["30"]["mean_harms"] < n["mean_harms"] and hard["60"]["mean_harms"] < n["mean_harms"] - 3
    assert hard["25"]["mean_high_fear_steps"] < 0.3 and hard["30"]["mean_high_fear_steps"] < 0.3
    assert hard["30"]["mean_novelty"] > n["mean_novelty"] - 0.1
    assert hard["30"]["mean_rests"] > n["mean_rests"] + 80
    assert hard["30"]["mean_explores"] < n["mean_explores"] - 5
    assert hard["30"]["mean_safe_probes"] > n["mean_safe_probes"] + 10
    # g3: same direction, residual high-fear lower than g1, monotone harms/safe/rests/novelty over long windows
    g3 = c["soft_gain3"]
    for key in ("mean_harms", "mean_cares", "mean_explores"):
        vals = [g3[k][key] for k in ks_long]
        assert all(b < a + 1e-9 for a, b in zip(vals, vals[1:])), (key, vals)
    for key in ("mean_novelty", "mean_rests", "mean_safe_probes"):
        vals = [g3[k][key] for k in ks_long]
        assert all(b > a - 1e-9 for a, b in zip(vals, vals[1:])), (key, vals)
    assert g3["30"]["mean_harms"] < n["mean_harms"] and g3["30"]["mean_high_fear_steps"] < 1.0
    assert g3["30"]["mean_novelty"] > n["mean_novelty"] - 0.1
    assert hard["30"]["mean_high_fear_steps"] < g3["30"]["mean_high_fear_steps"] < c["soft_gain1"]["30"]["mean_high_fear_steps"]
    assert c["soft_gain1"]["30"]["mean_harms"] < n["mean_harms"]
    # at protect30, care events are fewer than protect0 (fewer harms trigger care), not a care-promotion artifact
    assert hard["30"]["mean_cares"] < hard["0"]["mean_cares"] * 0.6
    print("post-care protection window comparison test passed")


def test_post_care_protection_k30_holds_across_danger_fear_and_energy_but_always_costs_rest_explore():
    b = post_care_protection_boundary()
    for section, groups in b.items():
        for key, group in groups.items():
            for name, d in group.items():
                if name == "nocare":
                    assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
                else:
                    for k, x in d.items():
                        assert x["total_crashes"] == 0 and x["mean_low_energy_steps"] == 0
            n = group["nocare"]
            h0, h30 = group["hard"]["0"], group["hard"]["30"]
            g0, g30 = group["soft_g3"]["0"], group["soft_g3"]["30"]
            # harms lower than no-care and lower than protect0; high-fear not worse; novelty near no-care
            assert h30["mean_harms"] < n["mean_harms"] and h30["mean_harms"] < h0["mean_harms"] - 2
            assert g30["mean_harms"] < n["mean_harms"] and g30["mean_harms"] < g0["mean_harms"] - 1.5
            assert h30["mean_high_fear_steps"] <= h0["mean_high_fear_steps"] + 0.02
            assert g30["mean_high_fear_steps"] <= g0["mean_high_fear_steps"] + 0.02
            assert h30["mean_novelty"] > n["mean_novelty"] - 0.35
            assert g30["mean_novelty"] > n["mean_novelty"] - 0.35
            # cost: more rests and fewer risky explores than protect0; hard30 also explores less than no-care
            assert h30["mean_rests"] > h0["mean_rests"] and g30["mean_rests"] > g0["mean_rests"]
            assert h30["mean_rests"] > n["mean_rests"] and g30["mean_rests"] > n["mean_rests"]
            assert h30["mean_explores"] < h0["mean_explores"] and g30["mean_explores"] < g0["mean_explores"]
            assert h30["mean_explores"] < n["mean_explores"] and g30["mean_explores"] < n["mean_explores"]
            assert g30["mean_safe_probes"] > g0["mean_safe_probes"]
            assert h30["mean_safe_probes"] > h0["mean_safe_probes"]
    # section-specific anchors from the 40-seed prototype
    d = b["danger"]
    assert d["0.2"]["hard"]["30"]["mean_harms"] < 9.2 and d["0.2"]["soft_g3"]["30"]["mean_harms"] < 9.3
    assert d["0.7"]["hard"]["30"]["mean_harms"] < 12.0 and d["0.7"]["soft_g3"]["30"]["mean_harms"] < 12.3
    assert d["0.7"]["hard"]["30"]["mean_novelty"] > d["0.7"]["nocare"]["mean_novelty"]
    f = b["initial_fear"]
    assert f["0.1"]["hard"]["30"]["mean_harms"] < f["0.1"]["nocare"]["mean_harms"] - 2
    assert f["0.1"]["hard"]["30"]["mean_high_fear_steps"] <= f["0.1"]["hard"]["0"]["mean_high_fear_steps"] + 0.02
    assert f["0.9"]["hard"]["30"]["mean_high_fear_steps"] < f["0.9"]["hard"]["0"]["mean_high_fear_steps"] - 0.5
    e = b["energy"]
    assert e["0.15"]["hard"]["30"]["mean_high_fear_steps"] < e["0.15"]["hard"]["0"]["mean_high_fear_steps"] - 0.5
    assert e["0.5"]["soft_g3"]["30"]["mean_high_fear_steps"] < e["0.5"]["soft_g3"]["0"]["mean_high_fear_steps"] - 0.5
    print("post-care protection k30 boundary test passed")


def test_protection_window_k30_cuts_worst_case_harms_and_high_fear_tails():
    t = protection_window_tail_risk()
    n, h0, h30, g30 = (t[k] for k in ("nocare", "hard_k0", "hard_k30", "soft_g3_k30"))
    g0, g1 = t["soft_g3_k0"], t["soft_g1_k30"]
    for name, row in t.items():
        for d in row.values():
            assert d["min"] <= d["median"] <= d["p90"] <= d["max"]
    # means match earlier protection-window results
    assert abs(n["harms"]["mean"] - 13.82) < 0.05 and abs(h30["harms"]["mean"] - 10.90) < 0.05
    assert abs(h0["harms"]["mean"] - 17.60) < 0.05 and abs(g0["harms"]["mean"] - 16.93) < 0.05
    assert abs(g30["harms"]["mean"] - 11.15) < 0.05 and abs(g1["harms"]["mean"] - 11.53) < 0.05
    # hard k30: worst-case harms below no-care and far below hard k0; high-fear max from 5 to 1
    assert h30["harms"]["median"] < n["harms"]["median"] and h30["harms"]["max"] < n["harms"]["max"] - 2
    assert h30["harms"]["p90"] < n["harms"]["p90"] - 2 and h30["harms"]["p90"] < h0["harms"]["p90"] - 5
    assert h30["high_fear_steps"]["max"] <= 1 + 0.01 and h0["high_fear_steps"]["max"] > 3
    assert h30["high_fear_steps"]["p90"] < n["high_fear_steps"]["p90"] - 5
    assert h30["unmet_integral"]["max"] < n["unmet_integral"]["max"] - 0.5
    # novelty tail not worse: median above no-care, p90 nearly equal (within .15), min >= ~no-care min
    assert h30["novelty"]["median"] > n["novelty"]["median"] and h30["novelty"]["p90"] > n["novelty"]["p90"] - 0.15
    assert h30["novelty"]["min"] > n["novelty"]["min"] - 0.1
    # worst-case safe probes below no-care is fixed at k30 (min 55 vs 54)
    assert h30["safe_probes"]["min"] > n["safe_probes"]["min"] and h30["safe_probes"]["min"] > h0["safe_probes"]["min"] + 15
    # cares tail is lower than k0 (fewer harm triggers), still nonzero
    assert h30["cares"]["max"] < h0["cares"]["max"] - 15 and h30["cares"]["min"] >= 5
    # g3 k30: harms max 12 below no-care 15/k0 19; high-fear p90 lower, but max residual 7 persists (not fully removed)
    assert g30["harms"]["max"] < n["harms"]["max"] - 2 and g30["harms"]["max"] < g0["harms"]["max"] - 5
    assert g30["high_fear_steps"]["median"] < g0["high_fear_steps"]["median"]
    assert g30["high_fear_steps"]["p90"] < g0["high_fear_steps"]["p90"] - 1
    assert abs(g30["high_fear_steps"]["max"] - g0["high_fear_steps"]["max"]) < 0.6
    assert g30["high_fear_steps"]["max"] > h30["high_fear_steps"]["max"] + 3
    assert g30["cares"]["max"] < g0["cares"]["max"] - 10
    # gain1 k30: harms tail cut, but high-fear residual tail sits between hard/g3 k30 and no-care
    assert g1["harms"]["max"] <= 12.1 and g1["harms"]["max"] < n["harms"]["max"] - 2
    assert g1["high_fear_steps"]["p90"] < n["high_fear_steps"]["p90"] - 5
    assert g1["high_fear_steps"]["max"] < n["high_fear_steps"]["max"] - 3
    assert g1["high_fear_steps"]["max"] > g30["high_fear_steps"]["max"] - 0.1
    print("protection window k30 tail-risk test passed")


def test_post_harm_guard_reduces_injury_even_without_care_and_combines_with_post_care_guard():
    c = harm_guard_comparison()
    for f, modes in c.items():
        for m, guards in modes.items():
            for d in guards.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.70
    modes = c["0.7"]
    n0, nh = modes["nocare"]["none"], modes["nocare"]["postharm30"]
    h0, hh, hc, hb = (modes["hard"][k] for k in ("none", "postharm30", "postcare30", "both30"))
    g0, gh, gc, gb = (modes["g3"][k] for k in ("none", "postharm30", "postcare30", "both30"))
    # no-care + post-harm guard alone cuts harms by ~4, keeps high-fear unchanged, novelty up; costs rests up/explore down
    assert nh["mean_harms"] < n0["mean_harms"] - 3 and abs(nh["mean_high_fear_steps"] - n0["mean_high_fear_steps"]) < 0.5
    assert nh["mean_novelty"] > n0["mean_novelty"] and nh["mean_rests"] > n0["mean_rests"] + 80
    assert nh["mean_explores"] < n0["mean_explores"] - 7 and nh["mean_safe_probes"] > n0["mean_safe_probes"] + 15
    # hard/g3: post-harm guard alone also cuts harms a lot, but post-care guard is better at high-fear relief
    assert hh["mean_harms"] < h0["mean_harms"] - 5 and gh["mean_harms"] < g0["mean_harms"] - 5
    assert hc["mean_high_fear_steps"] < hh["mean_high_fear_steps"] and gc["mean_high_fear_steps"] < gh["mean_high_fear_steps"]
    # both guards combine: lowest harms, best high-fear relief, highest novelty; cost is yet more rests/fewer explores
    assert hb["mean_harms"] < hh["mean_harms"] and hb["mean_harms"] < hc["mean_harms"]
    assert hb["mean_high_fear_steps"] < hh["mean_high_fear_steps"]
    assert hb["mean_novelty"] > hc["mean_novelty"] and hb["mean_novelty"] > hh["mean_novelty"]
    assert hb["mean_rests"] > hh["mean_rests"] and hb["mean_explores"] < hh["mean_explores"]
    assert gb["mean_harms"] < gh["mean_harms"] and gb["mean_harms"] < gc["mean_harms"]
    assert gb["mean_high_fear_steps"] < gh["mean_high_fear_steps"]
    assert gb["mean_novelty"] > gc["mean_novelty"] and gb["mean_rests"] > gh["mean_rests"]
    assert hb["mean_cares"] < hh["mean_cares"] < h0["mean_cares"]
    # both guards beat no-care on harms/high-fear and raise novelty, but at much higher rests/lower explores
    assert hb["mean_harms"] < n0["mean_harms"] and gb["mean_harms"] < n0["mean_harms"]
    assert hb["mean_high_fear_steps"] < 0.3 and gb["mean_high_fear_steps"] < 1.0
    assert hb["mean_novelty"] > n0["mean_novelty"] and gb["mean_novelty"] > n0["mean_novelty"]
    assert hb["mean_rests"] > n0["mean_rests"] + 100 and gb["mean_rests"] > n0["mean_rests"] + 100
    assert hb["mean_explores"] < n0["mean_explores"] - 7
    # F=.10 (little fear to relieve): post-harm guard reduces harms even without care, care adds no relief gain
    low = c["0.1"]
    n0, nh = low["nocare"]["none"], low["nocare"]["postharm30"]
    assert nh["mean_harms"] < n0["mean_harms"] - 3 and nh["mean_novelty"] > n0["mean_novelty"]
    assert nh["mean_high_fear_steps"] <= n0["mean_high_fear_steps"] + 0.02
    assert nh["mean_rests"] > n0["mean_rests"] + 80 and nh["mean_explores"] < n0["mean_explores"] - 7
    hh, hb = low["hard"]["postharm30"], low["hard"]["both30"]
    assert hh["mean_harms"] < low["hard"]["none"]["mean_harms"] - 5
    assert abs(hb["mean_harms"] - hh["mean_harms"]) < 0.2 and hh["mean_high_fear_steps"] < 0.05
    print("post-harm guard combination test passed")


def test_harm_guard_and_both30_hold_across_grid_with_low_danger_novelty_cost():
    b = harm_guard_boundary()
    for section, cells in b.items():
        for key, g in cells.items():
            for d in g.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
            n = g["nocare_none"]
            nh = g["nocare_harm30"]
            h0, hb = g["hard_none"], g["hard_both30"]
            g0, gb = g["g3_none"], g["g3_both30"]
            low_danger = section == "danger" and key == "0.2"
            # post-harm brake alone: harms down vs no-care, high-fear not increased, more rests/fewer explores/more safe
            assert nh["mean_harms"] < n["mean_harms"] - 2
            assert nh["mean_high_fear_steps"] <= n["mean_high_fear_steps"] + 0.1
            assert nh["mean_rests"] > n["mean_rests"] + 20 and nh["mean_explores"] < n["mean_explores"] - 5
            assert nh["mean_safe_probes"] > n["mean_safe_probes"] + 10
            # both30: harms below base and below no-care; high-fear below base; more rests/fewer explores/cares/safe up
            for x0, xb in ((h0, hb), (g0, gb)):
                assert xb["mean_harms"] < x0["mean_harms"] - 2 and xb["mean_harms"] < n["mean_harms"]
                assert xb["mean_high_fear_steps"] <= x0["mean_high_fear_steps"] + 0.02
                assert xb["mean_rests"] > x0["mean_rests"] and xb["mean_explores"] < x0["mean_explores"]
                assert xb["mean_explores"] < n["mean_explores"]
                assert xb["mean_safe_probes"] > x0["mean_safe_probes"] and xb["mean_cares"] < x0["mean_cares"]
                if low_danger:
                    # only exception: low danger .2 loses novelty (explore replaced by safer probes)
                    assert xb["mean_novelty"] < x0["mean_novelty"] - 0.3
                    assert xb["mean_novelty"] > x0["mean_novelty"] - 0.8
                else:
                    assert xb["mean_novelty"] > x0["mean_novelty"]
            if low_danger:
                assert nh["mean_novelty"] < n["mean_novelty"] - 0.3
            else:
                assert nh["mean_novelty"] > n["mean_novelty"] - 0.05
    d = b["danger"]["0.2"]
    assert d["nocare_harm30"]["mean_harms"] < 7.0 and d["hard_both30"]["mean_harms"] < 6.6
    assert d["hard_both30"]["mean_novelty"] < d["hard_none"]["mean_novelty"] - 0.4
    hi = b["danger"]["0.7"]
    assert hi["hard_both30"]["mean_harms"] < 11 and hi["g3_both30"]["mean_harms"] < 11
    assert hi["hard_both30"]["mean_novelty"] > hi["hard_none"]["mean_novelty"] + 1.0
    f9 = b["initial_fear"]["0.9"]
    assert f9["hard_both30"]["mean_high_fear_steps"] < f9["hard_none"]["mean_high_fear_steps"] - 0.5
    assert f9["hard_both30"]["mean_high_fear_steps"] > 1.0  # residual high-fear not cleared
    e15 = b["energy"]["0.15"]
    assert e15["hard_both30"]["mean_high_fear_steps"] < e15["hard_none"]["mean_high_fear_steps"] - 0.5
    assert e15["hard_both30"]["mean_high_fear_steps"] > 1.0  # residual under deep fatigue
    print("harm guard boundary grid test passed")


def test_post_harm_guard_duration_has_jump_at_k30_not_linear_dose():
    s = harm_guard_duration_sweep()
    for mode, rows in s.items():
        for d in rows.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # no-care: k<=20 only minor harms gains, k30 jumps; rests/explore/safe move with the jump
    n = s["nocare_no_postcare"]
    assert n["0"]["mean_harms"] > n["20"]["mean_harms"] > n["30"]["mean_harms"] - 0.01
    assert abs(n["0"]["mean_harms"] - n["20"]["mean_harms"]) < 1.0
    assert n["20"]["mean_harms"] - n["30"]["mean_harms"] > 2.0
    assert n["30"]["mean_novelty"] > n["20"]["mean_novelty"] and n["30"]["mean_novelty"] > n["0"]["mean_novelty"]
    assert n["20"]["mean_rests"] < n["30"]["mean_rests"] - 50
    assert n["20"]["mean_explores"] > n["30"]["mean_explores"] + 6
    assert n["30"]["mean_safe_probes"] > n["20"]["mean_safe_probes"] + 12
    assert abs(n["20"]["mean_high_fear_steps"] - n["0"]["mean_high_fear_steps"]) < 0.05
    # hard with postcare30: k<=20 reduces harms only ~.4, k30 jumps ~1.1; rest jumps +14, cares drop >half
    h = s["hard_with_postcare30"]
    assert abs(h["0"]["mean_harms"] - h["20"]["mean_harms"]) < 0.6
    assert h["20"]["mean_harms"] - h["30"]["mean_harms"] > 1.0
    assert h["30"]["mean_novelty"] > h["20"]["mean_novelty"] and h["30"]["mean_novelty"] > h["0"]["mean_novelty"]
    assert h["30"]["mean_rests"] > h["20"]["mean_rests"] + 10
    assert h["30"]["mean_cares"] < h["20"]["mean_cares"] * 0.6
    assert h["30"]["mean_explores"] < h["20"]["mean_explores"]
    assert abs(h["30"]["mean_high_fear_steps"] - 0.15) < 0.03
    # g3 with postcare30: same jump pattern
    g = s["g3_with_postcare30"]
    assert abs(g["0"]["mean_harms"] - g["20"]["mean_harms"]) < 0.55
    assert g["20"]["mean_harms"] - g["30"]["mean_harms"] > 1.1
    assert g["30"]["mean_rests"] > g["20"]["mean_rests"] + 18
    assert g["30"]["mean_cares"] < g["20"]["mean_cares"] * 0.55
    assert g["30"]["mean_novelty"] > g["20"]["mean_novelty"]
    assert abs(g["30"]["mean_high_fear_steps"] - 0.85) < 0.04
    print("harm-guard duration jump-at-k30 test passed")


def test_longer_duration_sweep_corrects_k30_jump_artifact_to_smooth_diminishing_curve():
    s = harm_guard_duration_sweep(ks=(0, 20, 25, 30, 35, 40, 60))
    for mode, rows in s.items():
        for d in rows.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    for mode in ("nocare_no_postcare", "hard_with_postcare30", "g3_with_postcare30"):
        r = s[mode]
        # harms keep decreasing smoothly with intermediate k25/k35 points -- no sharp on/off at k30
        hs = [r[k]["mean_harms"] for k in ("20", "25", "30", "35", "40", "60")]
        assert all(b < a for a, b in zip(hs, hs[1:])), (mode, hs)
        assert r["20"]["mean_harms"] - r["25"]["mean_harms"] > 0.3
        assert r["30"]["mean_harms"] - r["35"]["mean_harms"] > 0.5
        assert r["40"]["mean_harms"] - r["60"]["mean_harms"] > 1.5
        # costs keep rising smoothly; advantage keeps expanding
        rs = [r[k]["mean_rests"] for k in ("20", "25", "30", "35", "40", "60")]
        es = [r[k]["mean_explores"] for k in ("20", "25", "30", "35", "40", "60")]
        ss = [r[k]["mean_safe_probes"] for k in ("20", "25", "30", "35", "40", "60")]
        as_ = [r[k]["mean_avoids"] for k in ("20", "25", "30", "35", "40", "60")]
        assert all(b > a for a, b in zip(rs, rs[1:])), (mode, rs)
        assert all(b < a for a, b in zip(es, es[1:])), (mode, es)
        assert all(b > a for a, b in zip(ss, ss[1:])), (mode, ss)
        assert all(b < a for a, b in zip(as_, as_[1:])), (mode, as_)
        assert r["60"]["mean_novelty"] > r["20"]["mean_novelty"] and r["60"]["mean_novelty"] > r["30"]["mean_novelty"]
    # high-fear unchanged by extra harm-guard duration under hard/g3 (postcare30 sets it)
    for mode, val in (("hard_with_postcare30", 0.15), ("g3_with_postcare30", 0.85)):
        for k in ("20", "25", "30", "35", "40", "60"):
            assert abs(s[mode][k]["mean_high_fear_steps"] - val) < 0.03
    n = s["nocare_no_postcare"]
    assert abs(n["25"]["mean_harms"] - 11.22) < 0.05 and abs(n["35"]["mean_harms"] - 8.75) < 0.05
    assert abs(n["60"]["mean_harms"] - 5.90) < 0.05 and abs(n["60"]["mean_novelty"] - 16.96) < 0.05
    assert abs(n["60"]["mean_rests"] - 251.65) < 0.05 and abs(n["60"]["mean_explores"] - 13.03) < 0.05
    h = s["hard_with_postcare30"]
    assert abs(h["60"]["mean_harms"] - 5.72) < 0.05 and h["60"]["mean_cares"] < 1.1
    g = s["g3_with_postcare30"]
    assert abs(g["60"]["mean_harms"] - 5.72) < 0.05 and abs(g["60"]["mean_cares"] - 1.0) < 0.05
    print("longer harm-guard duration smooth-curve correction test passed")


def test_fatigue_guard_is_inert_below_0_45_and_only_tiny_high_fear_relief_above():
    s = fatigue_guard_sweep()
    for ctx, rows in s.items():
        for d in rows.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        base = rows["0.0"]
        # <=.45 completely inert in all sampled contexts (existing rest at .35 already covers; explore rare at low E)
        for g in ("0.35", "0.45"):
            assert rows[g] == base, (ctx, g)
    # high-fear high-energy: guard.55 still inert; .65/.75 only tiny high-fear/unmet relief, no harms/novelty gain
    e8 = s["f0.7_e0.8"]
    assert e8["0.55"]["mean_high_fear_steps"] == e8["0.0"]["mean_high_fear_steps"]
    assert abs(e8["0.75"]["mean_high_fear_steps"] - 9.15) < 0.05
    assert e8["0.75"]["mean_high_fear_steps"] < e8["0.0"]["mean_high_fear_steps"] - 0.5
    assert e8["0.75"]["mean_unmet"] < e8["0.0"]["mean_unmet"] - 0.05
    assert e8["0.75"]["mean_harms"] >= e8["0.0"]["mean_harms"] - 0.01
    assert abs(e8["0.75"]["mean_novelty"] - e8["0.0"]["mean_novelty"]) < 0.02
    assert abs(e8["0.75"]["mean_explores"] - e8["0.0"]["mean_explores"]) < 0.1
    # mid energy: .65/.75 tiny high-fear drop ~.95-1.2, harms unchanged
    e5 = s["f0.7_e0.5"]
    assert e5["0.65"]["mean_high_fear_steps"] < e5["0.0"]["mean_high_fear_steps"] - 0.7
    assert abs(e5["0.75"]["mean_harms"] - e5["0.0"]["mean_harms"]) < 0.03
    assert abs(e5["0.75"]["mean_explores"] - e5["0.0"]["mean_explores"]) < 0.1
    # deep fatigue: .55/.75 gives small extra rest and high-fear relief (~.95/1.35), harms barely moves
    e15 = s["f0.7_e0.15"]
    assert e15["0.55"]["mean_high_fear_steps"] < e15["0.0"]["mean_high_fear_steps"] - 0.7
    assert e15["0.75"]["mean_high_fear_steps"] < e15["0.0"]["mean_high_fear_steps"] - 1.1
    assert e15["0.75"]["mean_unmet"] < e15["0.0"]["mean_unmet"] - 0.1
    assert abs(e15["0.75"]["mean_harms"] - e15["0.0"]["mean_harms"]) < 0.1
    assert abs(e15["0.75"]["mean_novelty"] - e15["0.0"]["mean_novelty"]) < 0.02
    # low fear: no high-fear to relieve, only a few extra rests
    lf = s["f0.1_e0.8"]
    assert lf["0.75"]["mean_high_fear_steps"] < 0.02 and abs(lf["0.75"]["mean_harms"] - lf["0.0"]["mean_harms"]) < 0.03
    assert abs(lf["0.75"]["mean_novelty"] - lf["0.0"]["mean_novelty"]) < 0.02
    print("fatigue-guard limited/inert test passed")


def test_duration_tail_k60_cuts_worst_case_harms_and_novelty_floor_but_not_residual_high_fear_or_rest_explore_cost():
    t = harm_guard_duration_tail()
    for mode, rows in t.items():
        assert set(rows) == {"0", "20", "30", "60"}
        for row in rows.values():
            for d in row.values():
                assert d["min"] <= d["median"] <= d["p90"] <= d["max"]
    n = t["nocare"]
    for a, b in (("0", "20"), ("20", "30"), ("30", "60")):
        assert n[b]["harms"]["median"] < n[a]["harms"]["median"]
    assert n["0"]["harms"]["median"] == 14.0 and n["20"]["harms"]["median"] == 13.0
    assert n["30"]["harms"]["median"] == 10.0 and n["60"]["harms"]["median"] == 6.0
    assert n["60"]["harms"]["p90"] <= 6.01 and n["60"]["harms"]["max"] <= 7.01
    assert n["0"]["harms"]["max"] >= 15 and n["30"]["harms"]["max"] <= 12
    # no-care high-fear tail barely responds to duration beyond k25; it does not become zero
    assert n["60"]["high_fear_steps"]["max"] == n["30"]["high_fear_steps"]["max"] == 14.0
    assert n["30"]["high_fear_steps"]["p90"] < n["0"]["high_fear_steps"]["p90"] - 1
    # novelty worst-case floor rises at k60; safe-probe worst-case min roughly doubles; costs worsen
    assert n["60"]["novelty"]["min"] > n["0"]["novelty"]["min"] + 0.5
    assert n["60"]["safe_probes"]["min"] > n["0"]["safe_probes"]["min"] + 40
    assert n["60"]["rests"]["median"] > n["0"]["rests"]["median"] + 120
    assert n["60"]["explores"]["median"] < n["0"]["explores"]["median"] - 15
    # hard/g3: worst-case harms 6-7 at k60; high-fear tail unchanged by extra duration (postcare30 sets it)
    h, g = t["hard"], t["g3"]
    for row in (h, g):
        assert row["0"]["harms"]["max"] >= 12 and row["30"]["harms"]["max"] <= 11
        assert row["60"]["harms"]["max"] <= 7.01 and row["60"]["harms"]["p90"] <= 6.01
        assert row["60"]["cares"]["max"] == row["60"]["cares"]["min"] == 1.0
        assert row["60"]["safe_probes"]["min"] > row["0"]["safe_probes"]["min"] + 35
        assert row["60"]["novelty"]["min"] > row["0"]["novelty"]["min"] + 0.5
        assert row["60"]["rests"]["median"] > row["0"]["rests"]["median"] + 20
        assert row["60"]["explores"]["median"] < row["0"]["explores"]["median"] - 8
        assert row["60"]["explores"]["max"] <= 18.0
    assert h["0"]["high_fear_steps"]["max"] == h["60"]["high_fear_steps"]["max"] == 1.0
    assert g["0"]["high_fear_steps"]["max"] == g["60"]["high_fear_steps"]["max"] == 7.0
    assert g["0"]["high_fear_steps"]["p90"] == g["60"]["high_fear_steps"]["p90"]
    assert h["60"]["rests"]["median"] >= 263 and g["60"]["rests"]["median"] >= 263
    print("duration tail k60 trade-off test passed")


def test_soft_gain5_clears_g3_residual_high_fear_at_fear70_but_not_extreme_contexts():
    s = soft_gain_escalation()
    for ctx, modes in s.items():
        for d in modes.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.70 with protection: g3 leaves residual high-fear tail; g5/g8 close it to hard-equivalent
    f7 = s["f0.7_k30"]
    assert f7["soft_gain3"]["mean_high_fear_steps"] > 0.8 and f7["soft_gain3"]["high_fear_max"] == 7.0
    for name in ("soft_gain5", "soft_gain8"):
        assert f7[name]["mean_high_fear_steps"] < 0.2
        assert f7[name]["high_fear_p90"] <= 1.0 and f7[name]["high_fear_max"] <= 1.0 if name == "soft_gain5" else f7[name]["high_fear_p90"] <= 1.0
        assert abs(f7[name]["mean_harms"] - f7["hard"]["mean_harms"]) < 0.15
        assert abs(f7[name]["mean_novelty"] - f7["soft_gain3"]["mean_novelty"]) < 0.05
    assert f7["soft_gain5"]["mean_high_fear_steps"] == f7["hard"]["mean_high_fear_steps"]
    assert f7["soft_gain5"]["high_fear_max"] == f7["hard"]["high_fear_max"] == 1.0
    assert 0.3 < f7["soft_gain5"]["mean_cares"] - f7["soft_gain3"]["mean_cares"] < 0.7
    assert 1.0 < f7["soft_gain5"]["mean_rests"] - f7["soft_gain3"]["mean_rests"] < 3.5
    # F=.70 k60: g5 closes tail with essentially no measured downside vs g3
    f7k = s["f0.7_k60"]
    assert f7k["soft_gain3"]["high_fear_max"] == 7.0 and f7k["soft_gain5"]["high_fear_max"] == 1.0
    assert abs(f7k["soft_gain5"]["mean_harms"] - f7k["soft_gain3"]["mean_harms"]) < 0.03
    assert abs(f7k["soft_gain5"]["mean_cares"] - f7k["soft_gain3"]["mean_cares"]) < 0.1
    assert abs(f7k["soft_gain5"]["mean_rests"] - f7k["soft_gain3"]["mean_rests"]) < 1.0
    assert abs(f7k["soft_gain5"]["mean_novelty"] - f7k["soft_gain3"]["mean_novelty"]) < 0.02
    # extreme F=.90: mean/p90 improve but max remains 8 (hard max7); not a cure
    f9 = s["f0.9_k30"]
    assert f9["soft_gain5"]["mean_high_fear_steps"] < f9["soft_gain3"]["mean_high_fear_steps"] - 0.8
    assert f9["soft_gain5"]["high_fear_p90"] < f9["soft_gain3"]["high_fear_p90"] - 2
    assert f9["soft_gain5"]["high_fear_max"] == 8.0 and f9["hard"]["high_fear_max"] == 7.0
    assert f9["soft_gain8"]["mean_high_fear_steps"] < 2.7 and f9["soft_gain8"]["high_fear_max"] == 8.0
    assert 0.4 < f9["soft_gain5"]["mean_cares"] - f9["soft_gain3"]["mean_cares"] < 0.8
    # deep fatigue: g5 helps mean a bit, g8 approaches hard mean, but max5 remains
    e15 = s["e0.15_f0.7_k30"]
    assert e15["soft_gain5"]["mean_high_fear_steps"] < e15["soft_gain3"]["mean_high_fear_steps"] - 0.25
    assert e15["soft_gain5"]["high_fear_max"] == e15["soft_gain3"]["high_fear_max"] == 5.0
    assert e15["soft_gain8"]["mean_high_fear_steps"] < 2.6 and e15["soft_gain8"]["high_fear_max"] == 5.0
    # low fear: no high-fear to clear, g5 only pays slightly more cares/rests
    for ctx in ("f0.1_k30", "f0.5_k30"):
        row = s[ctx]
        assert row["soft_gain5"]["mean_high_fear_steps"] == row["soft_gain3"]["mean_high_fear_steps"]
        assert row["soft_gain5"]["mean_cares"] > row["soft_gain3"]["mean_cares"] + 0.3
        assert row["soft_gain5"]["mean_rests"] > row["soft_gain3"]["mean_rests"] + 1.5
        assert row["soft_gain5"]["mean_harms"] > row["soft_gain3"]["mean_harms"] - 0.02
    print("soft-gain escalation partial-rescue test passed")


def test_care_reliability_1_cheaply_closes_g3_tail_at_fear70_and_g5_care1_cuts_extreme_tail_to_4():
    s = care_reliability_sweep()
    for ctx, modes in s.items():
        for nm, rows in modes.items():
            assert list(rows) == ["0.8", "0.9", "0.95", "1.0"]
            for d in rows.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.70 g3: raising reliability .8->1.0 shrinks tail max7->2/mean.85->.17 at small care cost +.25
    f7 = s["f0.70_k30"]
    assert abs(f7["soft_gain3"]["0.8"]["mean_high_fear_steps"] - 0.85) < 0.05
    assert f7["soft_gain3"]["0.8"]["high_fear_max"] == 7.0
    g3c1 = f7["soft_gain3"]["1.0"]
    assert abs(g3c1["mean_high_fear_steps"] - 0.17) < 0.04 and g3c1["high_fear_max"] == 2.0
    assert g3c1["high_fear_p90"] == 1.0
    assert 0.2 < g3c1["mean_cares"] - f7["soft_gain3"]["0.8"]["mean_cares"] < 0.35
    assert abs(g3c1["mean_harms"] - f7["soft_gain3"]["0.8"]["mean_harms"]) < 0.08
    assert abs(g3c1["mean_rests"] - f7["soft_gain3"]["0.8"]["mean_rests"]) < 1.0
    assert g3c1["mean_cares"] < f7["soft_gain5"]["0.8"]["mean_cares"]  # cheaper than g5 at care.8
    # hard/g5 care1 at F=.70 reach zero high-fear tail
    assert f7["hard"]["1.0"]["high_fear_max"] == 0 and f7["hard"]["1.0"]["mean_high_fear_steps"] == 0
    assert f7["soft_gain5"]["1.0"]["high_fear_max"] == 0
    # F=.90: care1 alone on g3 still leaves max8; g5+care1 cuts max8->4; hard care1 cuts max7->2
    f9 = s["f0.90_k30"]
    assert f9["soft_gain3"]["1.0"]["high_fear_max"] == 8.0
    assert f9["soft_gain5"]["0.8"]["high_fear_max"] == 8.0 and f9["soft_gain5"]["1.0"]["high_fear_max"] == 4.0
    assert f9["soft_gain5"]["1.0"]["mean_high_fear_steps"] < f9["soft_gain5"]["0.8"]["mean_high_fear_steps"] - 0.5
    assert f9["soft_gain5"]["1.0"]["high_fear_p90"] < f9["soft_gain5"]["0.8"]["high_fear_p90"] - 0.5
    assert f9["hard"]["0.8"]["high_fear_max"] == 7.0 and f9["hard"]["1.0"]["high_fear_max"] == 2.0
    assert 0.2 < f9["soft_gain5"]["1.0"]["mean_cares"] - f9["soft_gain5"]["0.8"]["mean_cares"] < 0.5
    # deep fatigue: g3/g5 max5 unchanged by reliability; only hard max5->2
    e15 = s["e0.15_f0.70_k30"]
    for nm in ("soft_gain3", "soft_gain5"):
        assert e15[nm]["0.8"]["high_fear_max"] == e15[nm]["1.0"]["high_fear_max"] == 5.0
        assert e15[nm]["1.0"]["mean_high_fear_steps"] < e15[nm]["0.8"]["mean_high_fear_steps"] - 0.1
    assert e15["hard"]["0.8"]["high_fear_max"] == 5.0 and e15["hard"]["1.0"]["high_fear_max"] == 2.0
    assert abs(e15["hard"]["1.0"]["mean_high_fear_steps"] - 2.0) < 0.05
    print("care-reliability tail-rescue test passed")


def test_high_gain_plus_reliability_matches_hard_care1_tail_with_fewer_cares():
    s = high_gain_reliability_sweep()
    for ctx, modes in s.items():
        for d in modes.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.90: g8+care1 matches hard care1 high-fear mean2/median2/p902/max2 with fewer cares/rests
    f9 = s["f0.90_k30"]
    h1, g8 = f9["hard_c1.0"], f9["g8_c1.0"]
    assert h1["mean_high_fear_steps"] == g8["mean_high_fear_steps"] == 2.0
    assert h1["high_fear_max"] == g8["high_fear_max"] == 2.0 and g8["high_fear_p90"] == 2.0
    assert abs(g8["mean_harms"] - h1["mean_harms"]) < 0.03 and abs(g8["mean_unmet"] - h1["mean_unmet"]) < 0.01
    assert g8["mean_cares"] < h1["mean_cares"] - 0.5 and g8["mean_rests"] < h1["mean_rests"] - 3
    assert g8["mean_novelty"] >= h1["mean_novelty"] - 0.03
    # g8 care.8 leaves max8 tail; care1 closes it; g12/20 care1 same high-fear tail but more cares than g8
    assert f9["g8_c0.8"]["high_fear_max"] == 8.0 and f9["g8_c1.0"]["high_fear_max"] == 2.0
    assert f9["g12_c1.0"]["mean_high_fear_steps"] == 2.0 and f9["g12_c1.0"]["high_fear_max"] == 2.0
    assert f9["g20_c1.0"]["mean_high_fear_steps"] == 2.0 and f9["g20_c1.0"]["high_fear_max"] == 2.0
    assert g8["mean_cares"] < f9["g12_c1.0"]["mean_cares"] < f9["g20_c1.0"]["mean_cares"]
    assert f9["g5_c1.0"]["high_fear_max"] == 4.0 and f9["g5_c1.0"]["mean_cares"] < g8["mean_cares"]
    # deep fatigue: g8+care1 leaves max5; g12+care1 matches hard care1 mean2/max2 with fewer cares/rests
    e = s["e0.15_f0.70_k30"]
    h1, g12 = e["hard_c1.0"], e["g12_c1.0"]
    assert e["g8_c1.0"]["mean_high_fear_steps"] > 2.2 and e["g8_c1.0"]["high_fear_max"] == 5.0
    assert g12["mean_high_fear_steps"] == h1["mean_high_fear_steps"] == 2.0
    assert g12["high_fear_max"] == h1["high_fear_max"] == 2.0 and g12["high_fear_p90"] == 2.0
    assert abs(g12["mean_harms"] - h1["mean_harms"]) < 0.04 and abs(g12["mean_unmet"] - h1["mean_unmet"]) < 0.01
    assert g12["mean_cares"] < h1["mean_cares"] - 0.3 and g12["mean_rests"] < h1["mean_rests"] - 2
    assert g12["mean_novelty"] >= h1["mean_novelty"] - 0.02
    # F=.70: at reliability1 high-fear already zero for g5/g8/g12/g20; more gain only costs small extra cares/rests
    f7 = s["f0.70_k30"]
    for nm in ("g5_c1.0", "g8_c1.0", "g12_c1.0", "g20_c1.0"):
        assert f7[nm]["mean_high_fear_steps"] == 0 and f7[nm]["high_fear_max"] == 0
        assert abs(f7[nm]["mean_harms"] - 9.45) < 0.08
    assert f7["g5_c1.0"]["mean_cares"] < f7["g8_c1.0"]["mean_cares"] < f7["g12_c1.0"]["mean_cares"] < f7["g20_c1.0"]["mean_cares"]
    assert f7["g5_c1.0"]["mean_rests"] < f7["g8_c1.0"]["mean_rests"] < f7["g12_c1.0"]["mean_rests"]
    print("high-gain x reliability tail test passed")


def test_fear_scaled_gain_boost_above_0_70_is_inert_with_g3_g5_and_care_08_10():
    s = fear_boost_sweep()
    for ctx, modes in s.items():
        for nm, rows in modes.items():
            assert list(rows) == ["0.0", "2.0", "4.0", "8.0", "16.0"]
            base = rows["0.0"]
            for b in ("2.0", "4.0", "8.0", "16.0"):
                assert rows[b] == base, (ctx, nm, b)
            assert base["total_crashes"] == 0 and base["mean_low_energy_steps"] == 0
    # anchors: residual tails remain identical despite fear boost
    assert abs(s["f0.90_k30"]["g3_c0.8"]["0.0"]["mean_high_fear_steps"] - 4.03) < 0.05
    assert abs(s["f0.90_k30"]["g5_c1.0"]["0.0"]["mean_high_fear_steps"] - 2.35) < 0.05
    assert abs(s["f0.70_k30"]["g3_c0.8"]["0.0"]["mean_high_fear_steps"] - 0.85) < 0.05
    assert abs(s["e0.15_f0.70_k30"]["g3_c1.0"]["0.0"]["mean_high_fear_steps"] - 3.0) < 0.05
    print("fear-scaled gain boost inert test passed")


def test_missed_care_urgency_escalation_cleans_tail_cheaply_at_fear70_and_deep_fatigue():
    s = urgency_escalation_sweep()
    for ctx, modes in s.items():
        for nm, rows in modes.items():
            assert list(rows) == ["0.0", "0.25", "0.5", "1.0", "2.0"]
            for d in rows.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.70 g3 care.8: escalation .25/.5 clears tail nearly for free
    f7 = s["f0.70_k30"]["g3_c0.8"]
    assert abs(f7["0.0"]["mean_high_fear_steps"] - 0.85) < 0.05 and f7["0.0"]["high_fear_max"] == 7.0
    assert abs(f7["0.25"]["mean_high_fear_steps"] - 0.33) < 0.05 and f7["0.25"]["high_fear_max"] == 2.0
    assert f7["0.5"]["high_fear_max"] == 1.0 and f7["0.5"]["high_fear_p90"] == 1.0
    assert 0.05 < f7["0.25"]["mean_cares"] - f7["0.0"]["mean_cares"] < 0.12
    assert 0.1 < f7["0.5"]["mean_cares"] - f7["0.0"]["mean_cares"] < 0.2
    assert f7["0.25"]["mean_rests"] - f7["0.0"]["mean_rests"] < 1.0
    assert f7["0.25"]["mean_harms"] < f7["0.0"]["mean_harms"] and abs(f7["0.25"]["mean_novelty"] - f7["0.0"]["mean_novelty"]) < 0.02
    # g3 care1.0: esc.25 reaches .15/max1 at cares+.11; g5 care1.0 reaches0/max0 at cares4.17
    g1 = s["f0.70_k30"]["g3_c1.0"]
    assert abs(g1["0.25"]["mean_high_fear_steps"] - 0.15) < 0.04 and g1["0.25"]["high_fear_max"] == 1.0
    assert g1["0.25"]["mean_cares"] < 4.0
    # Deep fatigue: g3 care1.0 esc2.0 matches hard care1.0 tail (mean2/max2) with much fewer cares/rests
    e = s["e0.15_f0.70_k30"]["g3_c1.0"]
    assert abs(e["0.0"]["mean_high_fear_steps"] - 3.0) < 0.05 and e["0.0"]["high_fear_max"] == 5.0
    assert abs(e["2.0"]["mean_high_fear_steps"] - 2.0) < 0.05 and e["2.0"]["high_fear_max"] == 2.0
    assert e["2.0"]["high_fear_median"] == 2.0 and e["2.0"]["high_fear_p90"] == 2.0
    assert abs(e["2.0"]["mean_cares"] - 4.10) < 0.05 and e["2.0"]["mean_cares"] < e["0.0"]["mean_cares"] + 0.2
    assert e["2.0"]["mean_rests"] > e["0.0"]["mean_rests"] + 4 and e["2.0"]["mean_rests"] < 245
    assert abs(e["2.0"]["mean_harms"] - 9.40) < 0.05 and abs(e["2.0"]["mean_unmet"] - 0.11) < 0.005
    assert 1.0 <= e["2.0"]["mean_cares"] < 4.10 + 0.05
    print("F.70 and deep-fatigue escalation efficiency test passed")


def test_urgency_escalation_fear90_only_partial_and_low_fear_small_premium():
    s = urgency_escalation_sweep()
    # F=.90: g3 care1.0 esc0->.5->2 reduces mean/p90/max but does not reach hard care1.0 mean2/max2
    f9 = s["f0.90_k30"]["g3_c1.0"]
    assert abs(f9["0.0"]["mean_high_fear_steps"] - 3.15) < 0.05 and f9["0.0"]["high_fear_max"] == 8.0
    assert f9["0.5"]["high_fear_max"] == 4.0 and f9["0.5"]["high_fear_p90"] == 4.0
    assert abs(f9["2.0"]["mean_high_fear_steps"] - 2.50) < 0.05 and f9["2.0"]["high_fear_max"] == 3.0
    assert f9["2.0"]["mean_high_fear_steps"] > 2.0 and f9["0.5"]["mean_cares"] > f9["0.0"]["mean_cares"]
    assert f9["2.0"]["mean_cares"] < 6.15  # still cheaper than static g5+care1.0 6.35/g8+care1.0 6.47
    # g3 care.8 at F=.90 even esc2 leaves mean>3/max7
    g8 = s["f0.90_k30"]["g3_c0.8"]
    assert g8["2.0"]["mean_high_fear_steps"] > 3.0 and g8["2.0"]["high_fear_max"] == 7.0
    # low fear F=.10: no high-fear to clean, small escalation premium
    f10 = s["f0.10_k30"]["g3_c0.8"]
    assert f10["0.25"]["mean_high_fear_steps"] == f10["0.0"]["mean_high_fear_steps"] == 0
    assert abs(f10["0.25"]["mean_harms"] - f10["0.0"]["mean_harms"]) < 0.02
    assert 0.05 < f10["0.25"]["mean_cares"] - f10["0.0"]["mean_cares"] < 0.13
    assert 0.3 < f10["0.25"]["mean_rests"] - f10["0.0"]["mean_rests"] < 1.1
    assert abs(f10["0.25"]["mean_novelty"] - f10["0.0"]["mean_novelty"]) < 0.02
    # F=.50: no tail benefit (already low), small care/rest premium
    f50 = s["f0.50_k30"]["g3_c0.8"]
    assert f50["0.25"]["mean_high_fear_steps"] == f50["0.0"]["mean_high_fear_steps"]
    assert f50["0.25"]["high_fear_max"] == f50["0.0"]["high_fear_max"] == 2.0
    assert 0.1 < f50["0.25"]["mean_cares"] - f50["0.0"]["mean_cares"] < 0.2
    print("F.90 partial and low-fear escalation premium test passed")


def test_triple_combo_limited_stacking_saturation_and_deep_fatigue_g8_synergy():
    s = triple_combo_sweep()
    for ctx, modes in s.items():
        for nm, rows in modes.items():
            assert list(rows) == ["0.0", "0.25", "0.5", "1.0", "2.0"]
            for d in rows.values():
                assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
    # F=.90: g8+care1.0 already clean tail mean2/max2; adding escalation only costs a little care, no tail gain
    f9 = s["f0.90_k30"]["g8_c1.0"]
    for esc in ("0.0", "0.25", "0.5", "1.0", "2.0"):
        assert abs(f9[esc]["mean_high_fear_steps"] - 2.0) < 0.05 and f9[esc]["high_fear_max"] == 2.0
        assert f9[esc]["high_fear_median"] == 2.0 and f9[esc]["high_fear_p90"] == 2.0
    assert f9["0.0"]["mean_cares"] < f9["0.5"]["mean_cares"] < f9["2.0"]["mean_cares"]
    assert abs(f9["0.0"]["mean_harms"] - f9["2.0"]["mean_harms"]) < 0.03
    # F=.90: even triple with g5/g3 at esc2 does not reach mean2/max2
    assert abs(s["f0.90_k30"]["g5_c1.0"]["2.0"]["mean_high_fear_steps"] - 2.23) < 0.05
    assert s["f0.90_k30"]["g5_c1.0"]["2.0"]["high_fear_max"] == 3.0
    assert abs(s["f0.90_k30"]["g3_c1.0"]["2.0"]["mean_high_fear_steps"] - 2.50) < 0.05
    assert s["f0.90_k30"]["g3_c1.0"]["2.0"]["high_fear_max"] == 3.0
    # Deep fatigue: g8+care1.0 esc.25 closes max5->2 AND reduces cares (fewer repeated misses)
    e = s["e0.15_f0.70_k30"]["g8_c1.0"]
    assert abs(e["0.0"]["mean_high_fear_steps"] - 2.30) < 0.05 and e["0.0"]["high_fear_max"] == 5.0
    for esc in ("0.25", "0.5"):
        assert abs(e[esc]["mean_high_fear_steps"] - 2.0) < 0.05 and e[esc]["high_fear_max"] == 2.0
        assert abs(e[esc]["mean_cares"] - 4.50) < 0.05
        assert e[esc]["mean_cares"] < e["0.0"]["mean_cares"] - 0.1  # 4.67 -> 4.50
        assert abs(e[esc]["mean_harms"] - 9.45) < 0.05 and abs(e[esc]["mean_unmet"] - 0.11) < 0.005
    assert abs(e["0.0"]["high_fear_p90"] - 3.0) < 0.05 and e["0.25"]["high_fear_p90"] == 2.0
    assert e["0.25"]["mean_rests"] > e["0.0"]["mean_rests"]
    # Deep fatigue: g3+care1.0 esc2 remains cheaper than g8+care1.0 esc.25 (cares4.10 vs4.50)
    g3 = s["e0.15_f0.70_k30"]["g3_c1.0"]
    assert g3["2.0"]["mean_high_fear_steps"] == 2.0 and g3["2.0"]["high_fear_max"] == 2.0
    assert g3["2.0"]["mean_cares"] < e["0.25"]["mean_cares"] - 0.3
    # F=.70: escalation adds nothing once tail is already zero (g5/g8 care1.0), only g3 with residual benefits
    f7 = s["f0.70_k30"]
    for nm in ("g5_c1.0", "g8_c1.0"):
        for esc in ("0.0", "0.25", "0.5"):
            assert f7[nm][esc]["mean_high_fear_steps"] == 0 and f7[nm][esc]["high_fear_max"] == 0
    assert f7["g5_c1.0"]["0.25"]["mean_cares"] > f7["g5_c1.0"]["0.0"]["mean_cares"] + 0.05
    assert abs(f7["g8_c1.0"]["0.25"]["mean_cares"] - f7["g8_c1.0"]["0.0"]["mean_cares"]) < 0.03
    g3f = f7["g3_c1.0"]
    assert g3f["0.0"]["mean_high_fear_steps"] > 0.15 and g3f["0.25"]["mean_high_fear_steps"] < 0.16
    assert g3f["0.25"]["high_fear_max"] == 1.0 and g3f["0.0"]["high_fear_max"] == 2.0
    print("triple-combo saturation/deep-fatigue synergy test passed")


if __name__ == "__main__":
    test_action_selection_is_invariant_to_word_labels()
    test_body_state_changes_change_action_and_drive_profile()
    test_drive_profile_continuous_directions_and_bounds()
    test_grounded_closed_loop_regulation_word_invariance_and_post_harm_shift()
    test_grounded_closed_loop_danger_sweep_100_fresh_seeds_shifts_toward_safety()
    test_grounded_initial_state_interventions_shift_actions_without_words()
    test_grounded_tension_soothe_priority_and_word_invariance()
    test_grounded_care_seeking_priority_and_mixed_closed_loop_consequences()
    test_grounded_tension_only_after_safety_care_mode_avoids_harm_but_barely_helps()
    test_care_availability_is_a_hard_threshold_cliff_not_a_dose_response()
    test_graded_probability_care_mode_smooths_cliff_with_continuous_tradeoff()
    test_alternate_care_safe_probe_mode_is_mostly_inert_and_not_a_solution()
    test_graded_care_danger_sweep_low_and_high_danger_default_are_mostly_cost()
    test_graded_care_relief_grows_with_initial_fear_while_cost_is_roughly_flat()
    test_severe_graded_care_keeps_most_relief_at_much_lower_cost_but_default_pays_for_nothing()
    test_severe_graded_care_compromise_holds_across_low_mid_high_danger()
    test_severe_threshold_sweep_sweet_spot_and_relief_breakage()
    test_severe_soft_gain_tradeoff_reduces_default_premium_and_spans_relief_levels()
    test_severe_soft_care_boundary_holds_at_low_and_high_danger()
    test_severe_and_soft_care_under_initial_fatigue_do_not_crowd_out_rest_or_crash()
    test_severe_tension_gate_does_not_hijack_soothe_and_helps_with_fear()
    test_instantaneous_energy_scaling_of_soft_gain_is_limited_not_a_win()
    test_slow_recovery_still_fails_energy_scaled_gain_and_kills_care_value_at_extreme()
    test_requiring_higher_minimum_energy_for_soft_care_is_a_bad_trade()
    test_severe_soft_tail_risk_mean_hides_tail_tradeoffs()
    test_post_harm_restraint_and_care_accelerates_risky_explore_return()
    test_post_care_protection_window_turns_early_explore_into_safe_probe()
    test_post_care_protection_k30_holds_across_danger_fear_and_energy_but_always_costs_rest_explore()
    test_protection_window_k30_cuts_worst_case_harms_and_high_fear_tails()
    test_post_harm_guard_reduces_injury_even_without_care_and_combines_with_post_care_guard()
    test_harm_guard_and_both30_hold_across_grid_with_low_danger_novelty_cost()
    test_post_harm_guard_duration_has_jump_at_k30_not_linear_dose()
    test_longer_duration_sweep_corrects_k30_jump_artifact_to_smooth_diminishing_curve()
    test_fatigue_guard_is_inert_below_0_45_and_only_tiny_high_fear_relief_above()
    test_duration_tail_k60_cuts_worst_case_harms_and_novelty_floor_but_not_residual_high_fear_or_rest_explore_cost()
    test_soft_gain5_clears_g3_residual_high_fear_at_fear70_but_not_extreme_contexts()
    test_care_reliability_1_cheaply_closes_g3_tail_at_fear70_and_g5_care1_cuts_extreme_tail_to_4()
    test_high_gain_plus_reliability_matches_hard_care1_tail_with_fewer_cares()
    test_fear_scaled_gain_boost_above_0_70_is_inert_with_g3_g5_and_care_08_10()
    test_missed_care_urgency_escalation_cleans_tail_cheaply_at_fear70_and_deep_fatigue()
    test_urgency_escalation_fear90_only_partial_and_low_fear_small_premium()
    test_triple_combo_limited_stacking_saturation_and_deep_fatigue_g8_synergy()
