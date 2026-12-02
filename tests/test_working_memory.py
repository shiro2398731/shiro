r"""工作记忆测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.working_memory import WorkingMemory  # noqa: E402


def test_item_decays_and_disappears():
    wm = WorkingMemory(decay=0.5, floor=0.3, ttl=100)
    wm.add("a", "A", 1.0, ("now",), 0)
    wm.decay(1)
    assert len(wm.items()) == 1 and wm.items()[0].activation == 0.5
    wm.decay(2)
    assert len(wm.items()) == 0
    print("       decay to removal")


def test_refresh_extends():
    wm = WorkingMemory(decay=0.5, floor=0.1, ttl=100)
    wm.add("a", "A", 0.8, ("now",), 0)
    wm.decay(1)
    wm.add("a", "A", 0.9, ("now",), 2)
    assert len(wm.items()) == 1 and wm.items()[0].hits == 2
    print("       refresh hits=2")


def test_capacity_evicts():
    wm = WorkingMemory(capacity=2, decay=1.0, floor=0.0, ttl=100)
    wm.add("a", "A", 0.9, ("x",), 0)
    wm.add("b", "B", 0.8, ("x",), 0)
    wm.add("c", "C", 0.7, ("x",), 0)
    keys = [i.key for i in wm.items()]
    assert len(keys) == 2 and "c" not in keys and "a" in keys
    print("       capacity evicts weakest")


if __name__ == "__main__":
    test_item_decays_and_disappears()
    test_refresh_extends()
    test_capacity_evicts()
    print("\n3/3 passed")
