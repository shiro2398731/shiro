"""Tests for read-only P2 resource alert policy (no live P2 changes)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_resource_observe import append_watch_log, compute_alert, watch_summary  # noqa: E402


def test_alert_green_warning_critical_boundaries():
    assert compute_alert(7.54, 13.31, True)["level"] == "green"
    assert compute_alert(9.99, 8.01, True)["level"] == "green"
    w = compute_alert(11.71, 8.59, True)
    assert w["level"] == "warning" and "p2_ws>=10GB_or_os_free<=8GB" in w["reasons"]
    assert compute_alert(9.99, 8.0, True)["level"] == "warning"
    assert compute_alert(10.0, 20.0, True)["level"] == "warning"
    assert compute_alert(14.23, 6.31, True)["level"] == "warning"
    c1 = compute_alert(16.0, 20.0, True)
    assert c1["level"] == "critical" and "p2_ws>=16GB" in c1["reasons"]
    c2 = compute_alert(2.0, 4.0, True)
    assert c2["level"] == "critical" and "os_free<=4GB" in c2["reasons"]
    c3 = compute_alert(2.0, 20.0, False)
    assert c3["level"] == "critical" and "p2_health_not_ok" in c3["reasons"]
    print("alert policy boundary test passed")


def test_watch_summary_and_append_log():
    import tempfile
    from pathlib import Path
    out = {"time": "2026-12-21T00:00:00", "alert": compute_alert(11.0, 9.0, True),
           "p2_health": {"ok": True, "modules_ok": True},
           "dialogue_status": {"active_goal_text": "x", "active_goal_source": "memory",
                               "goal_idle_s": 1, "goal_total": 2, "evicted": 3, "recalls": 4,
                               "archive_recalls": 4, "memory_reinforcements": 5,
                               "goal_sources_window": {"memory": 1}, "last_output": "hello",
                               "last_candidate": None, "last_source": "withheld",
                               "last_ready": False, "semantic_available": False}}
    row = watch_summary(out)
    assert row["alert"] == "warning" and row["active_goal_text"] == "x" and row["evicted"] == 3
    p = Path(tempfile.mkdtemp()) / "watch.jsonl"
    append_watch_log(out, p); append_watch_log(out, p)
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2
    print("watch summary append-log test passed")


if __name__ == "__main__":
    test_alert_green_warning_critical_boundaries()
    test_watch_summary_and_append_log()
