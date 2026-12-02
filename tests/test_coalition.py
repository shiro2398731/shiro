r"""coalition 竞争测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.coalition import (  # noqa: E402
    CoalitionWorkspace, ContentNode,
)


def test_pair_beats_single_when_both_high():
    ws = CoalitionWorkspace()
    a = ContentNode("a", "A", 0.9, ("now",))
    b = ContentNode("b", "B", 0.9, ("now",))
    w = ws.compete([a, b])
    assert w is not None and len(w.nodes) == 2 and w.contents == ("A", "B")
    print("       pair .9+.9 ->", w.activation)


def test_single_beats_pair_when_one_low():
    ws = CoalitionWorkspace()
    a = ContentNode("a", "A", 0.9, ("now",))
    b = ContentNode("b", "B", 0.1, ("now",))
    w = ws.compete([a, b])
    assert w is not None and len(w.nodes) == 1, w
    print("       pair .9+.1 -> single", w.activation)


def test_different_tags_do_not_form_pair():
    ws = CoalitionWorkspace()
    a = ContentNode("a", "A", 0.9, ("x",))
    b = ContentNode("b", "B", 0.9, ("y",))
    w = ws.compete([a, b])
    assert w is not None and len(w.nodes) == 1, w
    print("       different tags -> single")


if __name__ == "__main__":
    test_pair_beats_single_when_both_high()
    test_single_beats_pair_when_one_low()
    test_different_tags_do_not_form_pair()
    print("\n3/3 passed")
