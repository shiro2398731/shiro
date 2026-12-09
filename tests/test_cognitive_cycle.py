"""Cognitive cycle contract tests (2026-12-09)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402


def test_input_does_not_force_output():
    c = CognitiveCycle(seed=1)
    c.observe("heard:1", "妈妈在吗", tags=("caregiver",))
    assert c.last_output is None
    r = c.step()
    assert r["output"] is None
    print("       observation alone yields no output")


def test_no_express_action():
    c = CognitiveCycle(seed=2)
    assert "express" not in [str(x) for x in c.available_actions()]
    print("       express is unavailable")


def test_repetition_changes_representation():
    c = CognitiveCycle(seed=3)
    c.observe("seen:1", "妈妈", tags=("caregiver",))
    first = c._top().hits
    c.observe("seen:1", "妈妈", tags=("caregiver",))
    assert c._top().hits > first
    print("       repeated observation changes the WM item")


def test_actions_are_not_a_fixed_sequence():
    c = CognitiveCycle(seed=4)
    c.observe("a", "x", tags=("t",), activation=1.0)
    c.observe("b", "y", tags=("t",), activation=0.8)
    actions = []
    for _ in range(40):
        actions.append(c.step()["action"])
    assert len(set(actions)) >= 2
    print("       mental actions compete:", sorted(set(actions)))


def test_cycle_uses_global_workspace():
    c = CognitiveCycle(seed=5)
    c.observe("a", "x", tags=("t",), activation=1.0)
    c.observe("b", "y", tags=("t",), activation=0.9)
    r = c.step()
    assert c.last_broadcast is not None
    assert r["broadcast"] is not None
    print("       cycle broadcasts a coalition:", r["broadcast"])


def test_monitor_is_read_only():
    c = CognitiveCycle(seed=6)
    c.observe("a", "x", tags=("t",), activation=1.0)
    c._monitor()
    assert c.last_monitor is not None
    assert c.last_output is None
    print("       monitor records load/uncertainty without output")


if __name__ == "__main__":
    test_input_does_not_force_output()
    test_no_express_action()
    test_repetition_changes_representation()
    test_actions_are_not_a_fixed_sequence()
    test_cycle_uses_global_workspace()
    test_monitor_is_read_only()
    print("\n6/6 passed")
