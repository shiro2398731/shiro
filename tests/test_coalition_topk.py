r"""top-k 广播测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.coalition import (  # noqa: E402
    CoalitionWorkspace, ContentNode, top_coalitions,
)


def test_top_k_keeps_more_content():
    ws = CoalitionWorkspace()
    a = ContentNode("a", "A", 0.9, ("now",))
    b = ContentNode("b", "B", 0.8, ("now",))
    c = ContentNode("c", "C", 0.7, ("now",))
    top1 = top_coalitions(ws, [a, b, c], k=1)
    top3 = top_coalitions(ws, [a, b, c], k=3)
    assert len(top1) == 1 and len(top3) >= 2
    print("       top1", len(top1), "top3", len(top3))


if __name__ == "__main__":
    test_top_k_keeps_more_content()
    print("\n1/1 passed")
