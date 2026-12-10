"""Meta policy tests (2026-12-11)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.meta import MetaLayer, MetaPolicy  # noqa: E402


def test_pressure_interrupt_threshold():
    assert not MetaPolicy().should_interrupt(7, 10)
    assert MetaPolicy().should_interrupt(8, 10)
    layer = MetaLayer()
    assert layer.request_if_pressured(7, 10) is None
    ev = layer.request_if_pressured(9, 10, step=3)
    assert ev is not None
    assert ev.source.value == "meta_request"
    assert len(layer.interrupts) == 1
    print("       meta interrupt only above high-water")


if __name__ == "__main__":
    test_pressure_interrupt_threshold()
    print("\n1/1 passed")
