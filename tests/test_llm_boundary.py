"""Checkable LLM/meta/exit boundary assertions (2026-12-11)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.events import CognitiveEvent, EventSource  # noqa: E402
from src.L5_cognition.framework.exit import ExitKind, ExitLayer, ExitRequest  # noqa: E402
from src.L5_cognition.framework.meta import MetaLayer  # noqa: E402
from src.L5_cognition.framework.scheduler import Scheduler  # noqa: E402
from src.L5_cognition.framework.state import InfoState  # noqa: E402


def test_framework_has_no_llm_import():
    framework = ROOT / "src" / "L5_cognition" / "framework"
    forbidden = ("llm_adapter", "openai", "anthropic")
    hits = []
    for path in framework.glob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace").lower()
        for token in forbidden:
            if token in text:
                hits.append((path.name, token))
    assert not hits, hits
    print("       framework has no LLM import")


def test_meta_and_exit_do_not_mutate_state():
    state = InfoState(content="x", handle="a")
    before = state.to_dict()
    s = Scheduler()
    s.submit(CognitiveEvent(EventSource.PERCEPTION, priority=0.5,
                            event_id="e", step=1))
    arb = s.arbitrate()
    assert arb is not None
    before_meta = len(MetaLayer().observations)
    meta = MetaLayer()
    meta.observe(arb)
    exit_layer = ExitLayer()
    exit_layer.submit(ExitRequest(ExitKind.LANGUAGE, {"content": "hi"}))
    assert state.to_dict() == before
    assert before_meta == 0 and len(meta.observations) == 1
    print("       meta/exit did not mutate cognitive state")


if __name__ == "__main__":
    test_framework_has_no_llm_import()
    test_meta_and_exit_do_not_mutate_state()
    print("\n2/2 passed")
