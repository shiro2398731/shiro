r"""价值扫描的回归（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from tools.value_sweep_probe import score_pair  # noqa: E402


def test_homeostasis_vs_exploration_flip():
    hold = {"mean_tension": 1.0, "final_energy": 1.0,
            "regions_visited": 1, "graph_edges": 10}
    leave = {"mean_tension": 2.0, "final_energy": 0.0,
             "regions_visited": 5, "graph_edges": 11}
    low = score_pair(hold, leave, 0.0)
    high = score_pair(hold, leave, 1.0)
    assert low["chosen"] == "hold", low
    assert high["chosen"] == "leave", high
    print("       alpha 0 -> hold; alpha 1 -> leave")


if __name__ == "__main__":
    test_homeostasis_vs_exploration_flip()
    print("\n1/1 passed")
