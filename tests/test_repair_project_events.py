"""Repair project-event tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.repair_project_events import missing_final  # noqa: E402


def test_missing_final_event():
    history = [{"text": "好好睡觉", "created": "c1",
                "status": "abandoned"}]
    rows = [{"type": "project", "event": "started",
             "text": "好好睡觉", "created": "c1"}]
    event = missing_final(history, rows)
    assert event and event["event"] == "abandoned"
    rows.append(event)
    assert missing_final(history, rows) is None
    print("       missing final project event")


if __name__ == "__main__":
    test_missing_final_event()
    print("\n1/1 passed")
