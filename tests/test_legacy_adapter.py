"""Legacy adapter/shadow runtime tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.legacy_adapter import (  # noqa: E402
    FrameworkOutputBridge, LegacyAdapter,
)
from src.L5_cognition.framework.runtime import CognitiveRuntime  # noqa: E402


def test_adapter_builds_record_event():
    ev = LegacyAdapter().heard_event("你好？", step=7)
    assert ev.source.value == "perception"
    assert ev.payload["record"].op_class.name == "TRANSFORM"
    assert ev.payload["inputs"][0].content == "你好？"
    assert ev.payload["inputs"][0].provenance == "heard"
    print("       adapter produced OperatorRecord event")


def test_shadow_runtime_executes():
    rt = CognitiveRuntime()
    rt.submit(LegacyAdapter().heard_event("你好？", step=1))
    arb = rt.tick()
    assert arb is not None
    assert rt.last_result is not None and rt.last_result.ok
    assert rt.trace[-1]["result"]["class"] == "transform"
    print("       shadow runtime executed transform")


def test_framework_output_bridge():
    bridge = FrameworkOutputBridge()
    text = bridge.language_request("你好？", step=1)
    assert text == "你好？"
    print("       framework output bridge produced:", text)


def test_framework_output_event_executes():
    rt = CognitiveRuntime()
    event = FrameworkOutputBridge().output_event("你好？", step=1)
    assert rt.submit(event)
    arb = rt.tick()
    assert arb is not None and arb.operator == "output"
    assert rt.last_result is not None
    text = LegacyAdapter().language_text(rt.last_result.exit_request)
    assert text == "你好？"
    print("       framework output event -> ExitRequest:", text)


if __name__ == "__main__":
    test_adapter_builds_record_event()
    test_shadow_runtime_executes()
    test_framework_output_bridge()
    test_framework_output_event_executes()
    print("\n4/4 passed")
