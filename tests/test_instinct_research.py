"""Tests for the Stage II no-language homeostatic candidate sandbox."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import (  # noqa: E402
    BodyState, DualTraceSafetyLearner, GrowthNeed, Option, SafetyCueLearner, choose_option,
    reacquisition_trials_dual, reacquisition_trials_fast, simulate_slow_behavior_tradeoff,
    simulate_slow_danger_tradeoff, simulate_context_safety,
    simulate_context_generalization,
    simulate_shadow_longrun, simulate_stochastic_homeostasis,
    simulate_safety_modulated_exploration,
    decide_under_safety_conflict, simulate_conflict_exploration,
    simulate_conflict_probe,
    simulate_risky_probe,
    simulate_risk_learning,
    simulate_cue_fear,
    simulate_fear_generalization,
    simulate_fear_extinction,
    simulate_verified_exposure,
    simulate_evidence_threshold,
    simulate_evidence_with_avoidance,
    simulate_adaptive_cooldown,
    simulate_safety_windows,
    simulate_random_safety_windows,
    simulate_online_cap_random_windows,
    simulate_elapsed_time_cap_random_windows,
    simulate_cue_window_cap_random_windows,
    simulate_cue_modulated_cooldown_random_windows,
    simulate_cue_verified_cooldown_random_windows,
    simulate_cue_adaptive_confirmation_random_windows,
    simulate_persistent_false_cue_random_windows,
    simulate_cue_trust_random_windows,
    simulate_cue_trust_probe_random_windows,
    simulate_cue_worsening_full_horizon,
    simulate_adaptive_probe_trust,
    shadow_trust_body_rollout,
    TrustProbePolicy,
    run_episode, simulate_care_signal, simulate_care_signal_extinction,
    simulate_care_signal_reacquisition, simulate_caregiving_style, simulate_separation,
    delta_trials_to_threshold,
)


def test_homeostatic_priorities_use_only_body_state():
    safe = Option("A", 0.16, -0.08, 0.0, 0.0)
    novel = Option("B", -0.14, 0.22, 1.0, 0.3)
    low = BodyState(energy=0.08, tension=0.5, tension_history=[0.1] * 8, growth=GrowthNeed(level=0.9))
    assert choose_option(low, [safe, novel], policy="homeostatic").key == "A"
    pain = BodyState(energy=0.5, tension=0.9, tension_history=[0.1] * 8, growth=GrowthNeed(level=0.9))
    assert choose_option(pain, [safe, novel], policy="homeostatic").key == "A"
    bored = BodyState(energy=0.8, tension=0.1, tension_history=[0.1] * 8, growth=GrowthNeed(level=0.9))
    assert choose_option(bored, [safe, novel], policy="homeostatic").key == "B"
    calm = BodyState(energy=0.8, tension=0.1, tension_history=[0.1] * 8, growth=GrowthNeed(level=0.1))
    assert choose_option(calm, [safe, novel], policy="homeostatic").key == "A"


def test_homeostatic_episode_has_novelty_without_starvation():
    h = run_episode("homeostatic", 240, seed=0)
    s = run_episode("always_safe", 240, seed=0)
    n = run_episode("always_novel", 240, seed=0)
    assert h["novelty_choices"] > 0 and s["novelty_choices"] == 0
    assert h["low_energy_steps"] < n["low_energy_steps"]
    assert n["low_energy_steps"] > 0
    assert h["mean_energy"] > n["mean_energy"]
    print("instinct sandbox tests passed")


def test_safety_cue_learning_and_separation_toy():
    learner = SafetyCueLearner(("A", "B"), alpha=0.25)
    for _ in range(48):
        learner.observe("A", 1.0); learner.observe("B", 0.0)
    assert learner.value["A"] > 0.9 and learner.value["B"] < 0.1
    assert learner.prefer(("A", "B")) == "A"
    learned_present = simulate_separation(True, False, 60)
    learned_absent = simulate_separation(True, True, 60)
    naive_present = simulate_separation(False, False, 60)
    naive_absent = simulate_separation(False, True, 60)
    assert learned_absent["mean_tension"] > learned_present["mean_tension"]
    assert learned_absent["mean_tension"] > naive_absent["mean_tension"]
    assert learned_present["approach_A_steps"] > 0
    print("instinct attachment sandbox test passed")


def test_caregiving_style_changes_safety_and_secure_base_exploration():
    stable = [simulate_caregiving_style(1.0, seed=s) for s in range(5)]
    unstable = [simulate_caregiving_style(0.4, seed=s) for s in range(5)]
    ms = sum(r["learned_safety_A"] for r in stable) / 5
    mu = sum(r["learned_safety_A"] for r in unstable) / 5
    assert ms > 0.9 and mu < 0.6
    assert sum(r["novelty_steps"] for r in stable) > sum(r["novelty_steps"] for r in unstable)
    assert all(r["low_energy_steps"] == 0 for r in stable + unstable)
    print("caregiving style toy test passed")


def test_care_signal_predictability_with_fixed_total_care():
    pred = simulate_care_signal(1.0, seed=0)
    random = simulate_care_signal(0.0, seed=0)
    assert pred["total_care"] == random["total_care"] == 90
    assert pred["learned_safety_S1"] > random["learned_safety_S1"]
    assert pred["novelty_steps"] > random["novelty_steps"]
    assert pred["safety_gap"] > 0.5
    print("care signal predictability toy test passed")


def test_extinction_reduces_safety_and_secure_base_exploration():
    fresh = simulate_care_signal_extinction(1.0, 0, seed=0)
    ext = simulate_care_signal_extinction(1.0, 60, seed=0)
    assert fresh["safety_S1_after_extinction"] > 0.9
    assert ext["safety_S1_after_extinction"] < 0.1
    assert fresh["novelty_steps"] > ext["novelty_steps"]
    print("care signal extinction toy test passed")


def test_reacquisition_returns_trust_and_exploration():
    low = simulate_care_signal_reacquisition(60, 0, seed=0)
    high = simulate_care_signal_reacquisition(60, 40, seed=0)
    assert low["safety_after_reacquisition"] < 0.1
    assert high["safety_after_reacquisition"] > 0.75
    assert high["novelty_steps"] > low["novelty_steps"]
    assert delta_trials_to_threshold(0.0) > 0
    print("care signal reacquisition toy test passed")


def test_slow_trace_speeds_trust_return_without_slowing_extinction():
    f = reacquisition_trials_fast(60)
    d = reacquisition_trials_dual(60)
    assert d["fast_after_extinction"] < 0.1  # fast behavior still distrusts
    assert d["slow_after_extinction"] > 0.2
    assert d["reacquire_trials_to_target"] < f["reacquire_trials_to_target"]
    l = DualTraceSafetyLearner()
    for _ in range(180): l.observe(1.0)
    for _ in range(60): l.observe(0.0)
    assert l.fast < 0.1 and l.slow > 0.2
    print("dual-trace slow safety test passed")


def test_slow_trace_behavior_tradeoff():
    fast = simulate_slow_behavior_tradeoff(0.0, 60)
    slow = simulate_slow_behavior_tradeoff(1.0, 60)
    assert slow["trials_to_below_gate"] > fast["trials_to_below_gate"]
    assert slow["reacquire_trials_to_gate"] < fast["reacquire_trials_to_gate"]
    assert slow["behavior_after_extinction"] > fast["behavior_after_extinction"]
    print("slow-trace behavior tradeoff test passed")


def test_slow_safety_trace_can_delay_avoiding_harmful_cue():
    fast = simulate_slow_danger_tradeoff(0.0, 120)
    slow = simulate_slow_danger_tradeoff(1.0, 120)
    assert slow["harm_exposures_while_approaching"] > fast["harm_exposures_while_approaching"]
    assert slow["trials_to_stop_approaching"] > fast["trials_to_stop_approaching"]
    print("slow-trace danger tradeoff test passed")


def test_context_sensitive_safety_discriminates_same_caregiver():
    sens = simulate_context_safety(True, seed=0)
    blind = simulate_context_safety(False, seed=0)
    assert sens["learned_A_safe"] > 0.9 and sens["learned_A_danger"] < -0.9
    assert sens["context_discrimination_accuracy"] > blind["context_discrimination_accuracy"] + 0.3
    assert sens["safe_approach_rate"] > 0.9 and sens["danger_avoid_rate"] > 0.9
    print("context safety discrimination test passed")


def test_similarity_generalization_vs_table():
    r = simulate_context_generalization(0.25)
    rows = {x["probe"]: x for x in r["rows"]}
    assert rows["near_safe"]["kernel_prediction"] > 0.5
    assert rows["near_danger"]["kernel_prediction"] < -0.5
    assert abs(rows["far_novel"]["kernel_prediction"]) < 0.2
    assert rows["near_safe"]["table_prediction"] == 0.0
    assert rows["far_novel"]["table_prediction"] == 0.0
    print("context generalization kernel vs table test passed")


def test_shadow_longrun_basic_invariants():
    r = simulate_shadow_longrun(0.28, 0.0, 1.001, [1.0] * 8, 480, 0)
    assert r["A_safe_rest_steps"] + r["B_novelty_steps"] == 480
    assert r["low_energy_steps"] <= 5
    assert r["novelty_fraction"] < 0.1
    assert 0.0 <= r["mean_energy"] <= 1.0
    print("shadow longrun invariants test passed")


def test_stochastic_homeostasis_threshold_tradeoff():
    low = simulate_stochastic_homeostasis(0.2, seed=0)
    high = simulate_stochastic_homeostasis(0.6, seed=0)
    assert low["novelty_steps"] > 0 and low["steps"] == high["steps"] == 240
    assert low["novelty_steps"] >= high["novelty_steps"]
    assert low["min_energy"] >= 0.0 and low["final_energy"] <= 1.0
    print("stochastic homeostasis threshold test passed")


def test_safety_modulates_exploration_threshold():
    secure = simulate_safety_modulated_exploration(1.0, seed=0)
    insecure = simulate_safety_modulated_exploration(0.0, seed=0)
    assert secure["learned_safety"] > 0.9 and insecure["learned_safety"] < 0.1
    assert secure["effective_growth_threshold"] < insecure["effective_growth_threshold"]
    assert secure["novelty_steps"] > insecure["novelty_steps"]
    assert secure["low_energy_steps"] <= 3
    print("safety-modulated exploration test passed")


def test_conflicting_safety_cues_cause_hesitation():
    assert decide_under_safety_conflict([1.0, 1.0]) == "explore"
    assert decide_under_safety_conflict([-1.0, -1.0]) == "avoid"
    assert decide_under_safety_conflict([1.0, -0.4]) == "hesitate"
    assert decide_under_safety_conflict([1.0, -1.0]) == "hesitate"
    assert decide_under_safety_conflict([0.0, 0.0]) == "hesitate"
    aware = simulate_conflict_exploration("conflict_aware", seed=0)
    avg = simulate_conflict_exploration("average_only", seed=0)
    assert aware["mode"] == "hesitate" and avg["mode"] == "explore"
    assert aware["novelty_steps"] < avg["novelty_steps"]
    print("safety conflict hesitation test passed")


def test_conflict_probe_resolves_safe_but_not_unsafe_environment():
    safe = simulate_conflict_probe("probe", 0.8, seed=0)
    danger = simulate_conflict_probe("probe", -0.8, seed=0)
    freeze = simulate_conflict_probe("freeze", 0.8, seed=0)
    avg_danger = simulate_conflict_probe("average", -0.8, seed=0)
    assert safe["probes"] > 0 and danger["probes"] > 0
    assert safe["novelty_steps"] > danger["novelty_steps"]
    assert freeze["novelty_steps"] == 0 and freeze["probes"] == 0
    assert danger["final_env_belief"] < safe["final_env_belief"]
    assert avg_danger["novelty_steps"] > danger["novelty_steps"]
    print("conflict probe test passed")


def test_risky_probe_risk_aware_avoids_more_injury():
    naive = simulate_risky_probe("naive", -0.8, 0.6, seed=0)
    aware = simulate_risky_probe("risk_aware", -0.8, 0.6, seed=0)
    assert naive["injuries"] > aware["injuries"]
    assert naive["probes"] > aware["probes"]
    assert aware["novelty_steps"] == 0
    assert aware["injuries"] >= 0
    print("risky probe injury avoidance test passed")


def test_risk_learner_retries_after_environment_becomes_safe():
    stop = simulate_risk_learning("risk_aware_stop", seed=0)
    learn = simulate_risk_learning("risk_learner", seed=0)
    assert learn["probes"] > 0 and stop["probes"] > 0
    assert learn["final_env_belief"] > stop["final_env_belief"]
    assert learn["novelty_steps"] >= 0 and stop["novelty_steps"] == 0
    assert learn["injuries_safe"] == 0
    print("risk learning retry test passed")


def test_cue_fear_is_specific_not_generalized():
    specific = [simulate_cue_fear("cue_specific", seed=s) for s in range(10)]
    gen = [simulate_cue_fear("generalized", seed=s) for s in range(10)]
    def m(rows, k): return sum(r[k] for r in rows) / len(rows)
    assert m(specific, "approach_B") > m(gen, "approach_B")
    assert m(specific, "final_fear_B") < m(gen, "final_fear_B")
    assert m(specific, "final_fear_A") > m(specific, "final_fear_B")
    print("cue-specific fear test passed")


def test_fear_generalization_kernel_vs_exact():
    exact = simulate_fear_generalization("exact")
    k25 = simulate_fear_generalization("kernel", sigma=0.25)
    k10 = simulate_fear_generalization("kernel", sigma=1.0)
    def row(r, name): return next(x for x in r["rows"] if x["probe"] == name)
    assert row(exact, "near_A")["avoid"] is False
    assert row(k25, "near_A")["avoid"] is True
    assert row(k25, "B_safe")["avoid"] is False
    assert row(k10, "B_safe")["avoid"] is True
    print("fear generalization kernel vs exact test passed")


def test_safe_exposure_extinguishes_near_fear_but_also_spills_to_A():
    first = simulate_fear_extinction(0)["points"]
    few = simulate_fear_extinction(2)["points"]
    many = simulate_fear_extinction(10)["points"]
    assert first["near_A_exposure"]["avoid"] is True
    assert few["near_A_exposure"]["avoid"] is False
    assert first["A_actual_injury"]["fear"] > many["A_actual_injury"]["fear"]
    assert many["A_actual_injury"]["avoid"] is False  # warning: spills over
    print("fear extinction spillover test passed")


def test_narrow_exposure_kernel_spares_the_true_danger():
    narrow = simulate_fear_extinction(20, sigma=0.25, sigma_exposure=0.02)["points"]
    assert narrow["near_A_exposure"]["fear"] < 0.2
    assert narrow["A_actual_injury"]["fear"] > 0.7
    assert narrow["A_actual_injury"]["avoid"] is True
    print("narrow exposure kernel test passed")


def test_evidence_gated_extinction_does_not_clear_unverified_A():
    r = simulate_verified_exposure(safe_exposures_near_A=20, safe_exposures_A=0)
    assert r["points"]["near_A"]["avoid"] is False
    assert r["points"]["A"]["avoid"] is True
    assert r["points"]["A"]["fear"] > 0.7
    s = simulate_verified_exposure(safe_exposures_near_A=20, safe_exposures_A=5)
    assert s["points"]["A"]["avoid"] is False
    print("evidence-gated extinction test passed")


def test_trust_needs_consecutive_safe_evidence():
    assert simulate_evidence_threshold(5, 0.0, 20, 0)["trials_to_clear"] == 5
    assert simulate_evidence_threshold(1, 0.0, 20, 0)["trials_to_clear"] == 1
    rows1 = [simulate_evidence_threshold(1, 0.8, 100, s)["cleared"] for s in range(200)]
    rows5 = [simulate_evidence_threshold(5, 0.8, 100, s)["cleared"] for s in range(200)]
    assert sum(rows1) > sum(rows5)
    print("evidence reliability threshold test passed")


def test_evidence_with_avoidance_rest_reduces_injuries():
    force_rows = [simulate_evidence_with_avoidance("force", 3, 0.5, 0, 100, s) for s in range(50)]
    rest_rows = [simulate_evidence_with_avoidance("rest_retry", 3, 0.5, 15, 100, s) for s in range(50)]
    force = {"injuries": sum(r["injuries"] for r in force_rows) / 50}
    rest = {"injuries": sum(r["injuries"] for r in rest_rows) / 50,
            "rested_trials": sum(r["rested_trials"] for r in rest_rows) / 50}
    stop = simulate_evidence_with_avoidance("stop", 3, 0.5, 0, 100, 0)
    assert rest["injuries"] < force["injuries"]
    assert rest["rested_trials"] > 0 and stop["injuries"] <= 1
    assert simulate_evidence_with_avoidance("rest_retry", 3, 0.0, 15, 100, 0)["trials_to_clear"] == 3
    print("evidence avoidance integration test passed")


def test_adaptive_cooldown_is_faster_when_safe_and_calmer_when_dangerous():
    adaptive_safe = [simulate_adaptive_cooldown("adaptive", 0.0, seed=s) for s in range(30)]
    fixed_safe = [simulate_adaptive_cooldown("fixed", 0.0, seed=s) for s in range(30)]
    adaptive_danger = [simulate_adaptive_cooldown("adaptive", 0.8, seed=s) for s in range(30)]
    force_danger = [simulate_adaptive_cooldown("force", 0.8, seed=s) for s in range(30)]
    assert sum(r["trials_to_clear"] for r in adaptive_safe) < sum(r["trials_to_clear"] for r in fixed_safe)
    assert sum(r["injuries"] for r in adaptive_danger) < sum(r["injuries"] for r in force_danger)
    print("adaptive cooldown test passed")


def test_adaptive_cooldown_recovers_after_safety_switch():
    force = simulate_adaptive_cooldown("force", 0.8, max_trials=240, seed=0, safe_after=100)
    adaptive = simulate_adaptive_cooldown("adaptive", 0.8, max_trials=240, seed=0, safe_after=100)
    assert force["cleared"]
    assert adaptive["cleared"]
    assert adaptive["trials_to_clear"] >= force["trials_to_clear"]
    print("cooldown recovery test passed")


def test_short_safe_windows_block_adaptive_recovery_more_than_force():
    force = [simulate_safety_windows("force", 10, seed=s) for s in range(30)]
    adaptive = [simulate_safety_windows("adaptive", 10, seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in force) > sum(r["cleared"] for r in adaptive)
    long_force = simulate_safety_windows("force", 140, seed=0)
    assert long_force["cleared"]
    print("short safety windows test passed")


def test_random_safety_window_recovery_and_force_advantage():
    short = [simulate_random_safety_windows("adaptive", 10, seed=s) for s in range(30)]
    long_ = [simulate_random_safety_windows("adaptive", 80, seed=s) for s in range(30)]
    force = [simulate_random_safety_windows("force", 10, seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in force) >= sum(r["cleared"] for r in short)
    assert sum(r["cleared"] for r in long_) >= sum(r["cleared"] for r in short)
    assert all(0 <= r["exposures"] for r in short)
    print("random safety windows test passed")


def test_cooldown_window_matching_short_cooldown_recovers_more_in_short_windows():
    short_cd = [simulate_random_safety_windows("fixed", 20, cooldown_fixed=4, seed=s) for s in range(30)]
    long_cd = [simulate_random_safety_windows("fixed", 20, cooldown_fixed=30, seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in short_cd) > sum(r["cleared"] for r in long_cd)
    print("cooldown-window matching test passed")


def test_bounded_adaptive_cooldown_beats_unbounded_in_short_windows():
    bounded = [simulate_random_safety_windows("adaptive", 10, max_cooldown=8, seed=s) for s in range(30)]
    unbounded = [simulate_random_safety_windows("adaptive", 10, max_cooldown=60, seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in bounded) > sum(r["cleared"] for r in unbounded)
    print("bounded adaptive cooldown test passed")


def test_online_cap_cooldown_outputs_valid_estimates():
    short = [simulate_online_cap_random_windows(10, seed=s) for s in range(30)]
    long_ = [simulate_online_cap_random_windows(80, seed=s) for s in range(30)]
    assert all(r["cap_final"] is not None and 6 <= r["cap_final"] <= 30 for r in short + long_)
    assert all(r["est_safe_run_final"] > 0 for r in short + long_)
    assert sum(r["cleared"] for r in long_) >= sum(r["cleared"] for r in short)
    print("online cap cooldown test passed")


def test_elapsed_interval_cap_adapts_to_window_scale():
    short = [simulate_elapsed_time_cap_random_windows(10, seed=s) for s in range(30)]
    long_ = [simulate_elapsed_time_cap_random_windows(80, seed=s) for s in range(30)]
    assert all(6 <= r["cap_final"] <= 45 for r in short + long_)
    assert all(r["est_interval_final"] > 0 for r in short + long_)
    assert sum(r["cleared"] for r in short) >= 0
    assert sum(r["cleared"] for r in long_) >= sum(r["cleared"] for r in short)
    print("elapsed interval cap test passed")


def test_independent_safety_cue_estimates_window_scale():
    short = [simulate_cue_window_cap_random_windows(10, cue_noise=0.0, seed=s) for s in range(30)]
    long_ = [simulate_cue_window_cap_random_windows(80, cue_noise=0.0, seed=s) for s in range(30)]
    assert all(r["cap_final"] is not None for r in short + long_)
    assert all(6 <= r["cap_final"] <= 45 for r in short + long_)
    clean = [simulate_cue_window_cap_random_windows(20, cue_noise=0.0, seed=s) for s in range(30)]
    noisy = [simulate_cue_window_cap_random_windows(20, cue_noise=0.2, seed=s) for s in range(30)]
    avg_clean = sum(r["est_window_final"] for r in clean) / len(clean)
    avg_noisy = sum(r["est_window_final"] for r in noisy) / len(noisy)
    assert avg_clean > avg_noisy  # noise breaks observed cue runs, shrinking estimate
    print("independent safety cue window estimate test passed")


def test_cue_modulated_behavior_uses_cue_directly():
    clean = [simulate_cue_modulated_cooldown_random_windows(20, cue_noise=0.0, seed=s) for s in range(30)]
    noisy = [simulate_cue_modulated_cooldown_random_windows(20, cue_noise=0.2, seed=s) for s in range(30)]
    assert all(r["trials_to_clear"] is not None for r in clean)
    assert sum(r["injuries"] for r in clean) < sum(r["injuries"] for r in noisy)
    assert all(r["exposures"] >= 3 for r in clean)
    print("cue-modulated behavior test passed")


def test_cue_confirmation_reduces_false_safe_injuries():
    one = [simulate_cue_verified_cooldown_random_windows(20, cue_noise=0.2, confirm_steps=1, seed=s) for s in range(30)]
    three = [simulate_cue_verified_cooldown_random_windows(20, cue_noise=0.2, confirm_steps=3, seed=s) for s in range(30)]
    assert sum(r["injuries"] for r in three) < sum(r["injuries"] for r in one)
    assert all(r["cleared"] for r in three)
    print("cue confirmation gate test passed")


def test_adaptive_confirmation_balances_speed_and_noise_safety():
    clean = [simulate_cue_adaptive_confirmation_random_windows(20, cue_noise=0.0, seed=s) for s in range(30)]
    noisy = [simulate_cue_adaptive_confirmation_random_windows(20, cue_noise=0.2, seed=s) for s in range(30)]
    assert all(r["cleared"] for r in clean + noisy)
    assert sum(r["trials_to_clear"] for r in clean) / len(clean) < 130
    assert sum(r["injuries"] for r in noisy) / len(noisy) < 10
    assert all(r["false_safe_injuries"] >= 0 for r in noisy)
    print("adaptive confirmation test passed")


def test_persistent_false_cue_still_hurts_even_with_adaptive_confirmation():
    a = simulate_persistent_false_cue_random_windows(20, k_mode="adaptive", seed=0)
    f1 = simulate_persistent_false_cue_random_windows(20, k_mode="fixed", fixed_k=1, seed=0)
    assert a["false_block_injuries"] > 10
    assert f1["false_block_injuries"] >= a["false_block_injuries"]
    print("persistent false cue test passed")


def test_cue_trust_drops_under_persistent_false_cue_and_limits_injuries():
    trust_rows = [simulate_cue_trust_random_windows(20, seed=s) for s in range(20)]
    k_rows = [simulate_persistent_false_cue_random_windows(20, k_mode="adaptive", seed=s) for s in range(20)]
    assert all(0.0 <= r["final_trust"] <= 1.0 for r in trust_rows)
    assert sum(r["false_block_injuries"] for r in trust_rows) < sum(r["false_block_injuries"] for r in k_rows)
    print("cue trust false-cue test passed")


def test_trust_probes_escape_lock_in_without_many_false_block_injuries():
    base = [simulate_cue_trust_random_windows(20, seed=s) for s in range(20)]
    probe = [simulate_cue_trust_probe_random_windows(20, probe_interval=20, seed=s) for s in range(20)]
    assert sum(r["cleared"] for r in base) == 0
    assert sum(r["cleared"] for r in probe) >= 15
    assert sum(r["false_block_injuries"] for r in probe) / len(probe) < 50
    print("trust probe escape test passed")


def test_trust_probes_follow_gradual_cue_recovery():
    rows = [simulate_cue_trust_probe_random_windows(20, probe_interval=20, heal_span=300, seed=s)
            for s in range(30)]
    cleared = [r for r in rows if r["cleared"]]
    assert len(cleared) >= 25
    assert sum(r["final_trust"] for r in cleared) / max(1, len(cleared)) > 0.6
    assert sum(r["transition_injuries"] for r in rows) / len(rows) < 20
    print("gradual cue recovery trust probe test passed")


def test_cue_worsening_trust_falls_and_probes_can_keep_hurting():
    probe = [simulate_cue_worsening_full_horizon(20, probe_interval=20, seed=s) for s in range(20)]
    no_probe = [simulate_cue_worsening_full_horizon(20, probe_interval=10**9, seed=s) for s in range(20)]
    assert sum(r["final_trust"] for r in probe) / len(probe) < 0.5
    assert sum(r["injury_bad"] for r in no_probe) == 0
    assert sum(r["injuries"] for r in probe) > sum(r["injuries"] for r in no_probe)
    print("cue worsening trust/probe cost test passed")


def test_adaptive_probe_backoff_balances_recovery_and_worsening():
    fixed_heal = [simulate_adaptive_probe_trust(20, mode="heal", initial_interval=20, max_interval=20, backoff=1.0, seed=s) for s in range(30)]
    back_heal = [simulate_adaptive_probe_trust(20, mode="heal", initial_interval=20, max_interval=80, backoff=2.0, seed=s) for s in range(30)]
    fixed_bad = [simulate_adaptive_probe_trust(20, mode="worsen", initial_interval=20, max_interval=20, backoff=1.0, seed=s) for s in range(30)]
    back_bad = [simulate_adaptive_probe_trust(20, mode="worsen", initial_interval=20, max_interval=80, backoff=2.0, seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in back_heal) >= 28
    assert sum(r["injuries"] for r in back_bad) < sum(r["injuries"] for r in fixed_bad)
    assert sum(r["cleared"] for r in fixed_heal) >= 28
    print("adaptive probe backoff balance test passed")


def test_ema_rate_probe_schedule_is_not_better_than_simple_backoff():
    rate_heal = [simulate_adaptive_probe_trust(20, mode="heal", initial_interval=20,
                  max_interval=80, min_interval=5, ema_init=0.7, ema_alpha=0.3,
                  schedule_mode="ema_rate", seed=s) for s in range(30)]
    exp_heal = [simulate_adaptive_probe_trust(20, mode="heal", initial_interval=20,
                 max_interval=80, backoff=2.0, schedule_mode="backoff", seed=s) for s in range(30)]
    rate_bad = [simulate_adaptive_probe_trust(20, mode="worsen", initial_interval=20,
                 max_interval=80, min_interval=5, ema_init=0.7, ema_alpha=0.3,
                 schedule_mode="ema_rate", seed=s) for s in range(30)]
    fixed_bad = [simulate_adaptive_probe_trust(20, mode="worsen", initial_interval=20,
                  max_interval=20, backoff=1.0, schedule_mode="backoff", seed=s) for s in range(30)]
    assert sum(r["cleared"] for r in rate_heal) <= sum(r["cleared"] for r in exp_heal)
    assert sum(r["injuries"] for r in rate_bad) < sum(r["injuries"] for r in fixed_bad)
    print("EMA rate probe schedule test passed")


def test_shadow_trust_body_rollout_invariants():
    for scenario in ("heal", "worsen"):
        r = shadow_trust_body_rollout(0.35, 0.0, 1.0, [1.0] * 8, scenario=scenario, steps=240, seed=0)
        assert r["rest_steps"] + r["novelty_steps"] == 240
        assert 0.0 <= r["final_energy"] <= 1.0
        assert 0.0 <= r["final_trust"] <= 1.0
        assert r["final_interval"] >= 20
    assert r["scenario"] == "worsen"
    print("shadow trust body rollout test passed")


def test_trust_probe_policy_interface_and_invariants():
    p = TrustProbePolicy()
    assert p.allows(True, 1) == (True, False)
    assert p.allows(False, 2) == (False, False)
    # resting / non-exploration must not verify the cue
    p.observe_outcome(True, explored=False, injured=False)
    assert p.trust == 1.0
    # first false-safe injury: trust halves to exactly threshold (.5), still allowed
    p.observe_outcome(True, explored=True, injured=True)
    assert p.trust == 0.5 and p.interval == 40
    assert p.allows(True, 10) == (True, False)
    # second injury: trust .25 < threshold, interval 80; must wait for a probe
    p.observe_outcome(True, explored=True, injured=True)
    assert p.trust == 0.25 and p.interval == 80
    assert p.allows(True, 10) == (False, False)
    assert p.allows(True, 59) == (False, False)  # elapsed 79 < 80
    assert p.allows(True, 60) == (True, True)
    assert p.allows(True, 61) == (False, False)
    # safe probing raises trust and resets interval
    p.observe_outcome(True, explored=True, injured=False)
    assert p.trust == 0.5 and p.interval == 20
    assert p.allows(True, 62) == (True, False)  # trust>=.5 now
    # cap and floor
    for _ in range(30):
        p.observe_outcome(True, explored=True, injured=True)
    assert p.interval == 80 and p.trust < 1e-6
    print("trust probe policy interface test passed")


if __name__ == "__main__":
    test_homeostatic_priorities_use_only_body_state()
    test_homeostatic_episode_has_novelty_without_starvation()
    test_safety_cue_learning_and_separation_toy()
    test_caregiving_style_changes_safety_and_secure_base_exploration()
    test_care_signal_predictability_with_fixed_total_care()
    test_extinction_reduces_safety_and_secure_base_exploration()
    test_reacquisition_returns_trust_and_exploration()
    test_slow_trace_speeds_trust_return_without_slowing_extinction()
    test_slow_trace_behavior_tradeoff()
    test_slow_safety_trace_can_delay_avoiding_harmful_cue()
    test_context_sensitive_safety_discriminates_same_caregiver()
    test_similarity_generalization_vs_table()
    test_shadow_longrun_basic_invariants()
    test_stochastic_homeostasis_threshold_tradeoff()
    test_safety_modulates_exploration_threshold()
    test_conflicting_safety_cues_cause_hesitation()
    test_conflict_probe_resolves_safe_but_not_unsafe_environment()
    test_risky_probe_risk_aware_avoids_more_injury()
    test_risk_learner_retries_after_environment_becomes_safe()
    test_cue_fear_is_specific_not_generalized()
    test_fear_generalization_kernel_vs_exact()
    test_safe_exposure_extinguishes_near_fear_but_also_spills_to_A()
    test_narrow_exposure_kernel_spares_the_true_danger()
    test_evidence_gated_extinction_does_not_clear_unverified_A()
    test_trust_needs_consecutive_safe_evidence()
    test_evidence_with_avoidance_rest_reduces_injuries()
    test_adaptive_cooldown_is_faster_when_safe_and_calmer_when_dangerous()
    test_adaptive_cooldown_recovers_after_safety_switch()
    test_short_safe_windows_block_adaptive_recovery_more_than_force()
    test_random_safety_window_recovery_and_force_advantage()
    test_cooldown_window_matching_short_cooldown_recovers_more_in_short_windows()
    test_bounded_adaptive_cooldown_beats_unbounded_in_short_windows()
    test_online_cap_cooldown_outputs_valid_estimates()
    test_elapsed_interval_cap_adapts_to_window_scale()
    test_independent_safety_cue_estimates_window_scale()
    test_cue_modulated_behavior_uses_cue_directly()
    test_cue_confirmation_reduces_false_safe_injuries()
    test_adaptive_confirmation_balances_speed_and_noise_safety()
    test_persistent_false_cue_still_hurts_even_with_adaptive_confirmation()
    test_cue_trust_drops_under_persistent_false_cue_and_limits_injuries()
    test_trust_probes_escape_lock_in_without_many_false_block_injuries()
    test_trust_probes_follow_gradual_cue_recovery()
    test_cue_worsening_trust_falls_and_probes_can_keep_hurting()
    test_adaptive_probe_backoff_balances_recovery_and_worsening()
    test_ema_rate_probe_schedule_is_not_better_than_simple_backoff()
    test_shadow_trust_body_rollout_invariants()
    test_trust_probe_policy_interface_and_invariants()
    test_slow_trace_behavior_tradeoff()
