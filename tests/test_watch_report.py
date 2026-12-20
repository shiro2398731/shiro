"""Tests for read-only watch-log trend summarizer."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_watch_report import summarize_watch  # noqa: E402


def test_watch_summary_synthetic():
    rows = [
        {"time": "t1", "alert": "green", "p2_ws_gb": 1.0, "os_free_gb": 20.0, "health_ok": True, "modules_ok": True,
         "active_goal_text": "妈妈在", "evicted": 10, "recalls": 2, "archive_recalls": 2},
        {"time": "t2", "alert": "warning", "p2_ws_gb": 11.5, "os_free_gb": 8.5, "health_ok": True, "modules_ok": True,
         "active_goal_text": "妈妈在", "evicted": 12, "recalls": 3, "archive_recalls": 3},
        {"time": "t3", "alert": "warning", "p2_ws_gb": 7.0, "os_free_gb": 12.0, "health_ok": True, "modules_ok": True,
         "active_goal_text": "今天有点安静", "evicted": 15, "recalls": 4, "archive_recalls": 4},
    ]
    s = summarize_watch(rows)
    assert s["n"] == 3 and s["alerts"] == {"green": 1, "warning": 2}
    assert s["ws_min"] == 1.0 and s["ws_min_time"] == "t1"
    assert s["ws_max"] == 11.5 and s["ws_max_time"] == "t2"
    assert s["os_free_min"] == 8.5
    assert s["evicted_delta"] == 5
    assert s["active_goal_text_transitions"] == ["妈妈在", "今天有点安静"]
    assert "warning_or_critical_seen" in s["flags"] and "ws_peak_warning" in s["flags"]
    assert "os_free_warning" not in s["flags"] and "evicted_growing" in s["flags"]
    assert summarize_watch([])["n"] == 0
    print("watch report summary test passed")


if __name__ == "__main__":
    test_watch_summary_synthetic()
