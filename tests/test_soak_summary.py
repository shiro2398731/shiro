"""Soak summary tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.soak_summary import summarize  # noqa: E402


def test_soak_summary_counts():
    rows = [
        {"t": 1, "health": {"ok": True, "project": "",
                            "source": "memory", "goal_idle_s": 4},
         "audit": {"ok": True}},
        {"t": 2, "health": {"ok": False, "project": "晨跑",
                            "source": "input", "goal_idle_s": 9},
         "maintenance": True, "audit": {"ok": False}},
    ]
    s = summarize(rows, now=1000.0)
    assert s["ticks"] == 2
    assert s["stale"] is True
    assert s["audit_failures"] == 1
    assert s["health_failures"] == 1
    assert s["health_failures_real"] == 0
    assert s["health_failures_unknown"] == 0
    assert s["maintenance_ticks"] == 1
    assert s["project_ticks"] == 1
    assert s["max_goal_idle_s"] == 9.0
    assert s["sources"] == {"memory": 1, "input": 1}
    print("       soak summary counts")


if __name__ == "__main__":
    test_soak_summary_counts()
    print("\n1/1 passed")
