"""Scheduler explicit cancellation tests (2026-12-11)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.events import CognitiveEvent, EventSource  # noqa: E402
from src.L5_cognition.framework.scheduler import Scheduler  # noqa: E402


def test_cancel_by_id_and_source():
    s = Scheduler()
    s.submit(CognitiveEvent(EventSource.INTERNAL_TIME, event_id="a", step=1))
    s.submit(CognitiveEvent(EventSource.INTERNAL_TIME, event_id="b", step=1))
    s.submit(CognitiveEvent(EventSource.PERCEPTION, event_id="c", step=1))
    assert s.cancel("a")
    assert not s.cancel("missing")
    assert s.cancel_source(EventSource.INTERNAL_TIME) == 1
    assert s.pending_count() == 1
    got = s.arbitrate()
    assert got is not None and got.event.event_id == "c"
    print("       cancel id/source; pending cleared correctly")


if __name__ == "__main__":
    test_cancel_by_id_and_source()
    print("\n1/1 passed")
