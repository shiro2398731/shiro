"""Capability contract tests: available / selectable / consequential (2026-12-05).

These test the interface, not a success claim. A RECALL action is available
and can produce a voluntary memory path; it is not forced and gets no bonus.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import sys

import copy

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.action import HOLD, LEAVE, RECALL, NAMES  # noqa: E402
from src.L5_cognition.action_values import ActionValues  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def _stream() -> Stream:
    st = Stream()
    src = pathlib.Path("data/state/l5_test_fixture.pkl")
    if not src.exists():
        src = pathlib.Path("data/state/l5.pkl")
    assert persist.load_l5(st, name=src.name)
    st.landscape.set_noise_amplitude(0.02)
    return st


def test_recall_is_available():
    assert NAMES[RECALL] == "recall"
    print("       recall in action names")


def test_values_start_neutral():
    av = ActionValues([HOLD, LEAVE, RECALL])
    assert av.value == {HOLD: 0.0, LEAVE: 0.0, RECALL: 0.0}
    print("       all action values start at zero")


def test_forced_recall_has_a_memory_effect():
    st = _stream()
    st.force_action = RECALL
    st.step()
    assert int(st._action) == RECALL
    assert st._voluntary_recall is not None
    assert st._last_recall_rewired >= 1
    print("       recall path", st._voluntary_recall.path[:3],
          "rewired", st._last_recall_rewired)


def test_hold_does_not_invent_recall():
    st = _stream()
    st.force_action = HOLD
    st.step()
    assert st._voluntary_recall is None
    print("       hold has no voluntary recall")


def test_recall_changes_the_memory_graph():
    base = _stream()
    hold = copy.deepcopy(base)
    rec = copy.deepcopy(base)
    for st, action in ((hold, HOLD), (rec, RECALL)):
        st.force_action = action
        st.landscape.set_noise_amplitude(0.0)
        st.step()
    assert len(rec.graph) > len(hold.graph)
    assert rec._last_recall_rewired >= 1
    print("       recall edges", len(hold.graph), "->", len(rec.graph))


def test_focus_is_spent_by_recall():
    st = _stream()
    st.use_focus = True
    st.force_action = RECALL
    st.landscape.set_noise_amplitude(0.0)
    st.step()
    assert st.focus.level < 1.0
    print("       focus after recall", round(st.focus.level, 3))


def test_empty_focus_blocks_recall():
    st = _stream()
    st.use_focus = True
    st.focus.level = 0.0
    st.force_action = RECALL
    st.landscape.set_noise_amplitude(0.0)
    st.step()
    assert st._voluntary_recall is None
    print("       empty focus -> no recall")


if __name__ == "__main__":
    test_recall_is_available()
    test_values_start_neutral()
    test_forced_recall_has_a_memory_effect()
    test_hold_does_not_invent_recall()
    test_recall_changes_the_memory_graph()
    test_focus_is_spent_by_recall()
    test_empty_focus_blocks_recall()
    print("\n7/7 passed")
