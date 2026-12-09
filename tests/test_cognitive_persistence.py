"""Cognitive continuity tests (2026-12-09)."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402


def test_learning_and_memory_survive_reload():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "cognitive.json"
    c = CognitiveCycle(enable_express=True, seed=3)
    c.observe("heard:1", "妈妈", tags=("caregiver",), activation=0.9)
    c.observe_text("妈妈抱抱")
    for _ in range(6):
        c.step()
    c.save(path)
    d = CognitiveCycle.load(path, enable_express=True)
    assert d is not None
    assert d.step_count == c.step_count
    assert d.language.unigram == c.language.unigram
    assert d.language.has_support()
    assert len(d.wm.items()) == len(c.wm.items())
    assert d.values.count == c.values.count
    print("       language/WM/values survived reload")


def test_no_preset_after_reload():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "cognitive.json"
    c = CognitiveCycle(enable_express=True, seed=4)
    c.observe_text("甲乙")
    c.save(path)
    d = CognitiveCycle.load(path, enable_express=True)
    d._express()
    assert d.last_output is not None
    assert set(d.last_output) <= set("甲乙")
    print("       expression after reload stays learned:", d.last_output)


if __name__ == "__main__":
    test_learning_and_memory_survive_reload()
    test_no_preset_after_reload()
    print("\n2/2 passed")
