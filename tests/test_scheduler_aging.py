"""Scheduler aging/fairness tests (2026-12-11)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.events import CognitiveEvent, EventSource  # noqa: E402
from src.L5_cognition.framework.scheduler import Scheduler  # noqa: E402


def test_aging_prevents_indefinite_starvation():
    s = Scheduler(aging_bonus=0.5)
    low = CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.1,
                          event_id="low", step=1)
    s.submit(low)
    winners = []
    for i in range(4):
        s.submit(CognitiveEvent(EventSource.PERCEPTION, priority=0.9,
                                event_id=f"high{i}", step=1))
        winners.append(s.arbitrate())
    assert any(a is not None and a.event.event_id == "low"
               for a in winners)
    low_arb = [a for a in winners if a is not None
               and a.event.event_id == "low"][0]
    assert low_arb.aged
    assert low_arb.effective_priority > low_arb.priority
    print("       low event won after aging:", low_arb.aged,
          low_arb.effective_priority)


def test_priority_still_wins_without_wait():
    s = Scheduler(aging_bonus=0.5)
    a = CognitiveEvent(EventSource.PERCEPTION, priority=0.4,
                      event_id="a", step=1)
    b = CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.8,
                      event_id="b", step=1)
    s.submit(a)
    s.submit(b)
    assert s.arbitrate().event.event_id == "b"
    print("       priority still wins without aging")


def test_max_age_discards_stale_events():
    s = Scheduler(max_age_ticks=2)
    old = CognitiveEvent(EventSource.INTERNAL_TIME, priority=0.1,
                         event_id="old", step=1)
    s.submit(old)
    for i in range(2):
        s.submit(CognitiveEvent(EventSource.PERCEPTION, priority=0.9,
                                event_id=f"h{i}", step=1))
        s.arbitrate()
    got = s.arbitrate()  # expires the stale old event
    assert got is None
    assert s.expired == 1
    assert s.pending_count() == 0
    print("       stale event expired:", s.expired)


if __name__ == "__main__":
    test_aging_prevents_indefinite_starvation()
    test_priority_still_wins_without_wait()
    test_max_age_discards_stale_events()
    print("\n3/3 passed")
