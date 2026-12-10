"""Internal-clock contract tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.clock import InternalClock  # noqa: E402
from src.L5_cognition.framework.legacy_adapter import (  # noqa: E402
    FrameworkOutputBridge, LegacyAdapter,
)
from src.L5_cognition.framework.runtime import CognitiveRuntime  # noqa: E402


def test_throttle_and_merge():
    clock = InternalClock(interval=1.0)
    assert clock.poll(0.0) is None
    assert clock.poll(0.5) is None
    first = clock.poll(1.0)
    assert first is not None and first.payload["merged"] == 1
    assert clock.poll(1.5) is None
    late = clock.poll(3.5)
    assert late is not None and late.payload["merged"] == 2
    print("       throttle/merge:", first.payload, late.payload)


def test_priority_decay_floor():
    clock = InternalClock(interval=1.0, base_priority=0.2,
                          priority_decay=0.05, priority_floor=0.05)
    clock.poll(0.0)
    event = clock.poll(10.0)
    assert event is not None
    assert event.priority >= 0.05
    assert event.priority < 0.2
    print("       priority decay:", event.priority)


def test_runtime_poll_clock_routes():
    rt = CognitiveRuntime()
    assert rt.poll_clock(0.0) is None
    arb = rt.poll_clock(1.0)
    assert arb is not None
    assert arb.route == "maintain"
    assert arb.operator is None
    assert rt.last_result is None
    print("       runtime clock routed internal_time, no execution")


def test_clock_contract_and_invalid_curve():
    clock = InternalClock(interval=1.0, priority_floor=0.02,
                          decay_curve="linear")
    c = clock.contract()
    assert c["poll_limit"] == 1
    assert c["merge"] == "count"
    assert c["priority_floor"] == 0.02
    try:
        InternalClock(decay_curve="exponential")
    except ValueError:
        print("       clock contract explicit; unsupported curve rejected")
        return
    raise AssertionError("unsupported curve accepted")


def test_enqueue_clock_does_not_mask_output():
    from src.L5_cognition.framework.executor import OperatorExecutor
    rt = CognitiveRuntime()
    rt.poll_clock(0.0)  # initialize next due
    rt.submit(FrameworkOutputBridge().output_event("你好", step=1))
    assert rt.enqueue_clock(1.0) is not None
    rt.tick()  # output priority 0.6 > clock 0.2
    assert rt.last_result is not None
    assert LegacyAdapter().language_text(rt.last_result.exit_request) == "你好"
    print("       clock enqueue does not mask output ExitRequest")


if __name__ == "__main__":
    test_throttle_and_merge()
    test_priority_decay_floor()
    test_runtime_poll_clock_routes()
    test_clock_contract_and_invalid_curve()
    test_enqueue_clock_does_not_mask_output()
    print("\n5/5 passed")
