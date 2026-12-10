"""Legacy adapter/shadow runtime tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.legacy_adapter import LegacyAdapter  # noqa: E402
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


if __name__ == "__main__":
    test_adapter_builds_record_event()
    test_shadow_runtime_executes()
    print("\n2/2 passed")
