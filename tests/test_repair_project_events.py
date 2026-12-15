"""Repair project-event tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.repair_project_events import missing_events  # noqa: E402


def test_missing_started_and_final_events():
    history = [{"text": "向目标前进", "created": "c1",
                "status": "completed"}]
    rows = []
    events = missing_events(history, rows)
    assert [e["event"] for e in events] == ["started", "completed"]
    rows.extend(events)
    assert missing_events(history, rows) == []
    print("       missing started and final project events")


if __name__ == "__main__":
    test_missing_started_and_final_events()
    print("\n1/1 passed")
