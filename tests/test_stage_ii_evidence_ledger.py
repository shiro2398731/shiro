"""Tests for Stage II evidence-ledger consistency and error detection."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_evidence_ledger_check import check_ledger  # noqa: E402


def test_ledger_entries_paths_statuses_and_live_scope_consistent():
    ledger = json.loads((ROOT / "docs/stage_ii_evidence_ledger.json").read_text(encoding="utf-8"))
    out = check_ledger(ledger)
    assert out["ok"] is True, out["errors"]
    assert out["entries"] >= 12
    assert out["status_counts"]["fresh100_replicated"] >= 3
    assert out["status_counts"]["mixed_or_limited"] >= 5
    assert out["status_counts"]["engineering_verified"] == 2
    assert out["live_integrated_modules"] == ["goal_guard_research", "short_loop_research"]
    integrated = next(e for e in ledger["entries"] if e["id"] == "integrated_adaptive_caution")
    assert len(integrated["docs"]) >= 17
    assert "docs/2026-12-21_mix_probe_period_sweep.md" in integrated["docs"]
    assert "docs/2026-12-21_mix_need_probe_activation.md" in integrated["docs"]
    assert "tests/test_need_probe_validation.py" in integrated["tests"]
    mixed = next(e for e in ledger["entries"] if e["id"] == "safe_value_aware_caution_fallback")
    assert "docs/2026-12-21_need_probe_100seed_validation.md" in mixed["docs"]
    assert "tests/test_need_probe_validation.py" in mixed["tests"]
    pure = next(e for e in ledger["entries"] if e["id"] == "pure_curiosity_triggered_probe")
    assert pure["scope"] == "isolated_toy" and pure["status"] == "mixed_or_limited"
    assert len(pure["docs"]) == 4 and len(pure["tests"]) == 3
    assert "docs/2026-12-21_pure_curiosity_boundaries_100seed_validation.md" in pure["docs"]
    assert "tests/test_curiosity_boundary_validation.py" in pure["tests"]
    grounded = next(e for e in ledger["entries"] if e["id"] == "grounded_action_proxy_constructed_interface")
    assert grounded["scope"] == "isolated_toy" and grounded["status"] == "mixed_or_limited"
    assert grounded["module"] == "src/L5_cognition/grounded_action_research.py"
    assert len(grounded["docs"]) == 54
    assert grounded["tests"] == ["tests/test_grounded_action_research.py", "tests/test_severe_care_validation.py", "tests/test_severe_care_danger_validation.py", "tests/test_severe_threshold_validation.py", "tests/test_severe_soft_validation.py", "tests/test_severe_soft_danger_validation.py", "tests/test_severe_care_energy_validation.py", "tests/test_severe_tension_gate_validation.py", "tests/test_severe_soft_tail_validation.py", "tests/test_severe_protection_boundary_validation.py", "tests/test_severe_protection_tail_validation.py", "tests/test_severe_harm_guard_validation.py", "tests/test_severe_harm_guard_boundary_validation.py", "tests/test_severe_harm_guard_duration_validation.py", "tests/test_severe_harm_guard_duration_tail_validation.py", "tests/test_severe_soft_gain_escalation_validation.py", "tests/test_severe_care_reliability_validation.py", "tests/test_severe_high_gain_reliability_validation.py", "tests/test_severe_urgency_escalation_validation.py"]
    assert "docs/2026-12-21_grounded_action_tension_soothe.md" in grounded["docs"]
    assert "tension" in grounded["summary"] and "soothe" in grounded["summary"]
    assert "docs/2026-12-21_grounded_action_care_seeking.md" in grounded["docs"]
    assert "docs/2026-12-21_grounded_care_mode_tension_only.md" in grounded["docs"]
    assert "seek_care" in grounded["summary"] and "tension_only_after_safety" in grounded["summary"]
    assert "mixed/negative" in grounded["summary"]
    assert "docs/2026-12-21_care_mode_100seed_validation.md" in grounded["docs"]
    assert "docs/2026-12-21_grounded_care_availability_cliff.md" in grounded["docs"]
    assert "hard >=.5 gate" in grounded["summary"] and "design artifacts" in grounded["summary"]
    assert "NOT real dose-response" in grounded["summary"]
    assert "docs/2026-12-21_grounded_care_graded_access.md" in grounded["docs"]
    assert "docs/2026-12-21_graded_care_100seed_validation.md" in grounded["docs"]
    assert "graded_probability" in grounded["summary"] and "no free optimum" in grounded["summary"]
    assert "docs/2026-12-21_grounded_care_alternate_safe_probe.md" in grounded["docs"]
    assert "care_alternate_safe_probe" in grounded["summary"] and "mostly inert/negative" in grounded["summary"]
    assert "docs/2026-12-21_graded_care_danger_sweep.md" in grounded["docs"]
    assert "Danger boundary" in grounded["summary"] and "mostly cost" in grounded["summary"]
    assert "docs/2026-12-21_graded_care_danger_100seed_validation.md" in grounded["docs"]
    assert "S2-178" in grounded["summary"] and "no net relief" in grounded["summary"]
    assert "docs/2026-12-21_graded_care_fear_100seed_validation.md" in grounded["docs"]
    assert "S2-181" in grounded["summary"] and "fixed-price comfort" in grounded["summary"]
    assert "docs/2026-12-21_grounded_care_severe_graded.md" in grounded["docs"]
    assert "Severe-only graded care" in grounded["summary"] and "NOT free" in grounded["summary"]
    assert "docs/2026-12-21_severe_graded_danger_100seed_validation.md" in grounded["docs"]
    assert "S2-186" in grounded["summary"] and "small no-relief premium" in grounded["summary"]
    assert "docs/2026-12-21_severe_graded_threshold_sweep.md" in grounded["docs"]
    assert "docs/2026-12-21_severe_threshold_100seed_validation.md" in grounded["docs"]
    assert "SEVERE THRESHOLD SWEEP" in grounded["summary"] and "No universal sweet spot" in grounded["summary"]
    assert "docs/2026-12-21_severe_soft_gain.md" in grounded["docs"]
    assert "docs/2026-12-21_severe_soft_100seed_validation.md" in grounded["docs"]
    assert "SOFT SEVERE GAIN" in grounded["summary"] and "continuous relief/cost surface" in grounded["summary"]
    assert "docs/2026-12-21_severe_soft_danger_sweep.md" in grounded["docs"]
    assert "docs/2026-12-21_severe_soft_danger_100seed_validation.md" in grounded["docs"]
    assert "SOFT DANGER BOUNDARY" in grounded["summary"] and "still no free optimum" in grounded["summary"]
    assert "docs/2026-12-21_severe_care_energy_sweep.md" in grounded["docs"]
    assert "docs/2026-12-21_severe_care_energy_100seed_validation.md" in grounded["docs"]
    assert "FATIGUE/ENERGY BOUNDARY" in grounded["summary"] and "Deep fatigue reduces both baseline distress and relief headroom" in grounded["summary"]
    assert "docs/2026-12-21_severe_care_tension_gate.md" in grounded["docs"]
    assert "TENSION-GATE CHECK" in grounded["summary"] and "does not hijack soothe" in grounded["summary"]
    assert "docs/2026-12-21_severe_tension_gate_100seed_validation.md" in grounded["docs"]
    assert "TENSION-GATE FRESH100 CONFIRMATION" in grounded["summary"] and "near-equivalent" in grounded["summary"]
    assert "docs/2026-12-21_severe_soft_energy_scaling_negative.md" in grounded["docs"]
    assert "NEGATIVE/LIMITED ENERGY-SCALED SOFT GAIN" in grounded["summary"] and "Not recommended, default behavior unchanged" in grounded["summary"]
    assert "docs/2026-12-21_severe_slow_recovery_scaling_negative.md" in grounded["docs"]
    assert "SLOW-RECOVERY FOLLOW-UP" in grounded["summary"] and "slower recovery does NOT rescue energy-scaled gain" in grounded["summary"]
    assert "docs/2026-12-21_severe_min_energy_negative.md" in grounded["docs"]
    assert "MINIMUM-ENERGY CARE GATE NEGATIVE" in grounded["summary"] and "raising the minimum energy before seeking care is a bad trade" in grounded["summary"]
    assert "docs/2026-12-21_severe_soft_tail_risk.md" in grounded["docs"]
    assert "docs/2026-12-21_severe_soft_tail_100seed_validation.md" in grounded["docs"]
    assert "TAIL RISK (fresh100 confirmation" in grounded["summary"] and "No dominating mode, no free care" in grounded["summary"]
    assert "docs/2026-12-21_post_care_protection_window.md" in grounded["docs"]
    assert "docs/2026-12-21_post_care_protection_boundary.md" in grounded["docs"]
    assert "docs/2026-12-21_protection_boundary_100seed_validation.md" in grounded["docs"]
    assert "POST-CARE PROTECTION WINDOW" in grounded["summary"] and "all-cell BAD=0" in grounded["summary"]
    assert "docs/2026-12-21_protection_window_tail_risk.md" in grounded["docs"]
    assert "docs/2026-12-21_protection_window_tail_100seed_validation.md" in grounded["docs"]
    assert "PROTECTION-WINDOW TAIL RISK" in grounded["summary"] and "g3 k30 high-fear p90 down4->3 but max9 residual tail remains" in grounded["summary"]
    assert "docs/2026-12-21_post_harm_protection_window.md" in grounded["docs"]
    assert "docs/2026-12-21_post_harm_guard_100seed_validation.md" in grounded["docs"]
    assert "POST-HARM PROTECTION WINDOW" in grounded["summary"] and "acts as an injury brake even with no care" in grounded["summary"]
    assert "docs/2026-12-21_harm_guard_boundary.md" in grounded["docs"]
    assert "docs/2026-12-21_harm_guard_boundary_100seed_validation.md" in grounded["docs"]
    assert "HARM-GUARD BOUNDARY" in grounded["summary"] and "low danger .20" in grounded["summary"] and "residual high-fear hard both2.94/g3 4.98" in grounded["summary"]
    assert "docs/2026-12-21_harm_guard_duration_sweep.md" in grounded["docs"]
    assert "HARM-GUARD DURATION SWEEP" in grounded["summary"] and "CORRECTED S2-232" in grounded["summary"]
    assert "k30 is NOT a discrete threshold" in grounded["summary"] and "coarse-grid artifact" in grounded["summary"]
    assert "docs/2026-12-21_harm_guard_duration_correction.md" in grounded["docs"]
    assert "docs/2026-12-21_harm_guard_duration_100seed_validation.md" in grounded["docs"]
    assert "DURATION FRESH100 CONFIRMATION" in grounded["summary"] and "no k30 threshold" in grounded["summary"]
    assert "docs/2026-12-21_fatigue_guard_limited.md" in grounded["docs"]
    assert "FATIGUE-RESERVE GUARD — LIMITED/NEGATIVE" in grounded["summary"] and "not recommended as a new mechanism" in grounded["summary"]
    assert "docs/2026-12-21_harm_guard_duration_tail_risk.md" in grounded["docs"]
    assert "HARM-GUARD DURATION TAIL" in grounded["summary"] and "high-fear tail does NOT improve with longer duration" in grounded["summary"]
    assert "docs/2026-12-21_harm_guard_duration_tail_100seed_validation.md" in grounded["docs"]
    assert "DURATION TAIL FRESH100 CONFIRMATION" in grounded["summary"] and "g3 k60 cares mean/median1 with range0-2" in grounded["summary"]
    assert "docs/2026-12-21_soft_gain_escalation_residual_tail.md" in grounded["docs"]
    assert "docs/2026-12-21_soft_gain_escalation_100seed_validation.md" in grounded["docs"]
    assert "SOFT-GAIN ESCALATION — PARTIAL TAIL RESCUE" in grounded["summary"] and "NOT universal" in grounded["summary"] and "g5 .29/0/1/2 (=hard .29/0/1/2)" in grounded["summary"]
    assert "docs/2026-12-21_care_reliability_residual_tail.md" in grounded["docs"]
    assert "docs/2026-12-21_care_reliability_100seed_validation.md" in grounded["docs"]
    assert "CARE-RELIABILITY TAIL RESCUE — PARTIAL, 100-SEED CORRECTED" in grounded["summary"] and "max9->7->7->5" in grounded["summary"] and "max STAYS8" in grounded["summary"]
    assert "docs/2026-12-21_high_gain_reliability_tail.md" in grounded["docs"]
    assert "docs/2026-12-21_high_gain_reliability_100seed_validation.md" in grounded["docs"]
    assert "HIGH-GAIN x RELIABILITY TAIL COMBO" in grounded["summary"] and "direction replicates at100 with narrower savings" in grounded["summary"] and "g8+care1.0 high-fear mean2.00/median2/p902/max2 equals hard care1.0" in grounded["summary"]
    assert "docs/2026-12-21_urgency_escalation_missed_care.md" in grounded["docs"]
    assert "docs/2026-12-21_urgency_escalation_100seed_validation.md" in grounded["docs"]
    assert "MISSED-CARE URGENCY ESCALATION — POSITIVE DYNAMIC CANDIDATE" in grounded["summary"] and "esc.5 cuts max9->2 and mean.94->.55 at cares+.17/rests+1.0" in grounded["summary"] and "cares4.43<5.48 (-1.05), rests241.3<245.4 (-4.1)" in grounded["summary"]
    assert "BY CONSTRUCTION" in grounded["summary"] and "NOT evidence" in grounded["summary"]
    print("evidence ledger consistency test passed")


def test_ledger_detects_bad_status_missing_doc_and_false_live_claim():
    ledger = json.loads((ROOT / "docs/stage_ii_evidence_ledger.json").read_text(encoding="utf-8"))
    bad = json.loads(json.dumps(ledger))
    bad["entries"][0]["status"] = "totally_proven"
    bad["entries"][0]["docs"].append("docs/does_not_exist_round141.md")
    for e in bad["entries"]:
        if e["id"] == "care_seeking_trust_memory":
            e["scope"] = "live_integrated"
    out = check_ledger(bad)
    assert out["ok"] is False
    errs = out["errors"]
    assert any(x.get("error") == "unknown_status" for x in errs)
    assert any(x.get("error") == "missing_or_bad_doc" for x in errs)
    assert any(x.get("id") == "care_seeking_trust_memory" and x.get("error") == "scope_registry_mismatch" for x in errs)
    print("evidence ledger error-detection test passed")


if __name__ == "__main__":
    test_ledger_entries_paths_statuses_and_live_scope_consistent()
    test_ledger_detects_bad_status_missing_doc_and_false_live_claim()
