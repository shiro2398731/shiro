"""Self-model snapshot tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402


def test_self_model_updates():
    c = CognitiveCycle(enable_express=True, seed=21)
    c.observe_text("你好？")
    c.observe("place:1", 10, tags=("place",))
    c.step()
    sm = c.self_model
    assert sm["step"] >= 1
    assert sm["last_action"] is not None
    assert sm["unresolved_concerns"] >= 1
    assert sm["language_tokens"] >= 2
    print("       self-model:", sm)


def test_self_model_survives_reload():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "cognitive.json"
    c = CognitiveCycle(enable_express=True, seed=22)
    c.observe_text("甲乙")
    c.observe("place:1", 1, tags=("place",))
    c.step()
    c.save(path)
    d = CognitiveCycle.load(path, enable_express=True)
    assert d is not None
    assert d.self_model["step"] == c.self_model["step"]
    assert d.self_model["language_tokens"] == c.self_model["language_tokens"]
    print("       self-model survived reload")


if __name__ == "__main__":
    test_self_model_updates()
    test_self_model_survives_reload()
    print("\n2/2 passed")
