r"""层内候选测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.candidates import collect_candidates  # noqa: E402


class _G:
    pressure = 0.5


class _Drive:
    last = [type("T", (), {"a": 1, "b": 2, "amount": 50.0})()]


class _Det:
    current_attractor = 7


class _SM:
    def predict(self, x):
        return 8


class _S:
    drive = _Drive()
    detector = _Det()
    self_model = _SM()
    _last_recall = None


def test_layers_submit_candidates():
    nodes = collect_candidates(_S(), {"tension": 40.0}, _G())
    keys = {n.key for n in nodes}
    assert {"L5.place", "L1.pred", "L2.state", "L4.drive", "L4.growth"} <= keys
    assert all("now" in n.tags for n in nodes)
    print("       layers submitted", sorted(keys))


if __name__ == "__main__":
    test_layers_submit_candidates()
    print("\n1/1 passed")
