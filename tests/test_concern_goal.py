"""Concern-to-goal precondition tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402
from src.L5_cognition.framework.dialogue import DialogueMemory  # noqa: E402


def test_novel_text_raises_concerns():
    c = CognitiveCycle()
    c.observe_text("量子海马")
    rows = c.unresolved_concerns()
    assert len(rows) >= 1
    top = max(rows, key=lambda r: float(r.get("tension", 0) or 0))
    phrase = DialogueMemory.goal_phrase(str(top.get("actual", "")))
    assert phrase == "量子海马"[:18]
    print(f"       concerns={len(rows)} goal={phrase}")


def test_rare_glyph_raises_concern():
    c = CognitiveCycle()
    c.observe_text("㵘")
    assert c.unresolved_concerns()
    print("       rare glyph raises concern")


def test_trim_keeps_unresolved_concern():
    c = CognitiveCycle()
    c.observe_text("旧话")
    c.concerns["prediction:old"] = {
        "resolved": True, "tension": 1.0, "created_step": 0}
    c.observe_text("㵘䨻䶮")
    assert c.unresolved_concerns()
    print("       trim keeps unresolved concern")


def test_goal_success_resolves_concern():
    c = CognitiveCycle()
    c.observe_text("㵘")
    assert c.unresolved_concerns()
    n = c.resolve_concern("㵘")
    assert n >= 1 and not c.unresolved_concerns()
    print("       goal success resolves concern")


if __name__ == "__main__":
    test_novel_text_raises_concerns()
    test_rare_glyph_raises_concern()
    test_trim_keeps_unresolved_concern()
    test_goal_success_resolves_concern()
    print("\n4/4 passed")
