"""Tests for read-only post-repair invariant audit (no live P2 changes)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_postrepair_audit import audit_snapshot  # noqa: E402


def _clean_state():
    status = {"active_goal_text": "", "active_goal_source": "", "goal_next_blocked": "memory_goal_fallback_disabled",
              "recalls": 0, "archive_recalls": 0, "evicted": 1158, "memory_reinforcements": 1653,
              "last_output": "", "last_recall": "", "last_candidate": None}
    memory = {"turns": [{"role": "heard", "text": "x"}], "active_goal": {}, "goal_history": [], "last_output": ""}
    health = {"ok": True, "errors": 0, "modules_ok": True}
    return status, memory, health


def test_clean_quiet_baseline_passes():
    status, memory, health = _clean_state()
    r = audit_snapshot(status, memory, 42, 5290979296, health, 0.16, 20.6, 20.8)
    assert r["ok"] is True and r["critical"] == [] and r["warnings"] == []
    rw = audit_snapshot(status, memory, 42, 5290979296, health, 11.0, 15.0, 20.8)
    assert rw["ok"] is True and "resource_warning" in rw["warnings"]
    print("clean quiet baseline audit test passed")


def test_violations_surface_without_mutating_state():
    status, memory, health = _clean_state()
    status["active_goal_text"] = "旧目标"
    status["recalls"] = 1
    memory["last_output"] = "碎片"
    r = audit_snapshot(status, memory, 4096, 5290979297, health, 17.0, 6.0, 2.0)
    assert r["ok"] is False
    for flag in ("active_goal_present", "recall_counter_changed", "memory_last_output_nonempty",
                 "archive_index_grew_from_clean_marker", "archive_size_changed", "resource_critical",
                 "disk_free_low"):
        assert flag in r["critical"] or flag in r["warnings"], flag
    print("violation audit test passed")


if __name__ == "__main__":
    test_clean_quiet_baseline_passes()
    test_violations_surface_without_mutating_state()
