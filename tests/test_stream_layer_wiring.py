"""Assert the existing L3/L4/L8 wiring in L5 Stream (not a full behavior test)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.stream import Stream  # noqa: E402


def test_stream_has_layer_wiring():
    st = Stream(dim=8)
    assert hasattr(st, "drive")
    assert hasattr(st, "regulation")
    assert hasattr(st, "identity")
    assert hasattr(st, "consolidator")
    assert hasattr(st, "poll_heard")
    print("       Stream wiring: drive/regulation/identity/consolidator/heard")


if __name__ == "__main__":
    test_stream_has_layer_wiring()
    print("\n1/1 passed")
