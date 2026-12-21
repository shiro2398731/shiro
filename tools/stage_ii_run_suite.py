"""Curated Stage II / maintenance regression suite runner (no live changes)."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_suite_results.json"
SUITE = [
    "tests/test_instinct_research.py",
    "tests/test_short_loop_research.py",
    "tests/test_dialogue_index_policy_research.py",
    "tests/test_goal_guard_research.py",
    "tests/test_goal_source_policy_research.py",
    "tests/test_candidate_safe_memory.py",
    "tests/test_p2_live_maintenance_guards.py",
    "tests/test_dialogue_runaway_guard.py",
    "tests/test_dialogue_loops.py",
    "tests/test_p2_health.py",
    "tests/test_memory_research.py",
    "tests/test_exploration_fatigue_research.py",
    "tests/test_need_priority_research.py",
    "tests/test_relief_efficiency_research.py",
    "tests/test_random_switch_validation.py",
    "tests/test_holdout_validation.py",
    "tests/test_large_validation.py",
    "tests/test_postrepair_audit.py",
    "tests/test_stage_ii_registry.py",
    "tests/test_integrated_safety_exploration.py",
    "tests/test_integrated_validation.py",
    "tests/test_integrated_threshold_sweep.py",
    "tests/test_care_seeking_research.py",
    "tests/test_care_validation.py",
    "tests/test_secure_base_exploration_research.py",
    "tests/test_secure_base_validation.py",
    "tests/test_threat_frequency_validation.py",
    "tests/test_window_size_validation.py",
    "tests/test_caution_validation.py",
    "tests/test_caution_recovery_validation.py",
    "tests/test_growing_validation.py",
    "tests/test_stage_ii_evidence_ledger.py",
    "tests/test_safe_value_validation.py",
    "tests/test_mix_validation.py",
    "tests/test_safe_switch_validation.py",
    "tests/test_danger_robustness_validation.py",
    "tests/test_need_probe_validation.py",
    "tests/test_backup_audit.py",
    "tests/test_curiosity_probe_validation.py",
    "tests/test_curiosity_boundary_validation.py",
    "tests/test_grounded_action_research.py",
    "tests/test_care_mode_validation.py",
    "tests/test_graded_care_validation.py",
    "tests/test_graded_care_danger_validation.py",
    "tests/test_graded_care_fear_validation.py",
    "tests/test_severe_care_validation.py",
    "tests/test_severe_care_danger_validation.py",
    "tests/test_severe_threshold_validation.py",
    "tests/test_severe_soft_validation.py",
    "tests/test_severe_soft_danger_validation.py",
    "tests/test_severe_care_energy_validation.py",
    "tests/test_severe_tension_gate_validation.py",
    "tests/test_severe_soft_tail_validation.py",
    "tests/test_severe_protection_boundary_validation.py",
    "tests/test_severe_protection_tail_validation.py",
    "tests/test_severe_harm_guard_validation.py",
    "tests/test_severe_harm_guard_boundary_validation.py",
    "tests/test_severe_harm_guard_duration_validation.py",
    "tests/test_severe_harm_guard_duration_tail_validation.py",
    "tests/test_severe_soft_gain_escalation_validation.py",
    "tests/test_severe_care_reliability_validation.py",
    "tests/test_severe_high_gain_reliability_validation.py",
    "tests/test_severe_urgency_escalation_validation.py",
    "tests/test_resource_alert_policy.py",
    "tests/test_watch_report.py",
]


def run_suite():
    results = []
    t0 = time.time()
    for rel in SUITE:
        p = ROOT / rel
        if not p.exists():
            results.append({"file": rel, "passed": False, "exit_code": None, "error": "missing"})
            continue
        t = time.time()
        try:
            r = subprocess.run([sys.executable, str(p)], cwd=str(ROOT), capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=180)
            lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
            results.append({"file": rel, "passed": r.returncode == 0, "exit_code": r.returncode,
                            "duration_s": round(time.time() - t, 2),
                            "last_line": lines[-1] if lines else "",
                            "stderr_tail": (r.stderr or "")[-300:] if r.returncode else ""})
        except Exception as e:
            results.append({"file": rel, "passed": False, "exit_code": None, "error": str(e)[:300]})
    out = {"note": "Curated Stage II/maintenance regression tests; read-only live; no LLM.",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "total": len(results),
           "passed": sum(1 for r in results if r.get("passed")), "failed": sum(1 for r in results if not r.get("passed")),
           "duration_s": round(time.time() - t0, 2), "results": results}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    out = run_suite()
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False))
    for r in out["results"]:
        print(("PASS" if r.get("passed") else "FAIL"), r["file"], r.get("duration_s"), r.get("last_line", ""))
    return 0 if out["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
