r"""intent 测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.coalition import Coalition, ContentNode  # noqa: E402
from src.L5_cognition.intent import select_intent  # noqa: E402


def test_no_coalition_no_intent():
    assert select_intent(None, 0.9, 0.25, 0.5) is None
    print("       no coalition -> inhibited")


def test_growth_coalition_leave():
    n = ContentNode("L4.growth", ("growth", 0.8), 0.8, ("now",))
    c = Coalition((n,), 0.8, "now")
    intent = select_intent(c, 0.9, 0.25, 0.8)
    assert intent is not None and intent.kind == "leave"
    print("       growth -> leave")


def test_other_coalition_hold():
    n = ContentNode("L5.place", ("cur", 1), 0.8, ("now",))
    c = Coalition((n,), 0.8, "now")
    intent = select_intent(c, 0.9, 0.25, 0.0)
    assert intent is not None and intent.kind == "hold"
    print("       no growth -> hold")


if __name__ == "__main__":
    test_no_coalition_no_intent()
    test_growth_coalition_leave()
    test_other_coalition_hold()
    print("\n3/3 passed")
