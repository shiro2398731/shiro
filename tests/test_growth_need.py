r"""成长需要测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.growth import GrowthNeed  # noqa: E402


def test_safe_no_growth_rises():
    g = GrowthNeed()
    for _ in range(10):
        g.update(energy=0.8, floor=0.25, new_region=False)
    assert g.pressure > 0.1
    print("       safe/no-growth -> pressure", round(g.pressure, 3))


def test_new_region_satisfies():
    g = GrowthNeed(level=0.8)
    g.update(energy=0.8, floor=0.25, new_region=True)
    assert g.pressure < 0.4
    print("       new region -> pressure", round(g.pressure, 3))


def test_unsafe_decays():
    g = GrowthNeed(level=0.5)
    for _ in range(5):
        g.update(energy=0.2, floor=0.25, new_region=False)
    assert g.pressure < 0.5
    print("       unsafe -> pressure", round(g.pressure, 3))


def test_stale_leave_decays():
    g = GrowthNeed(level=0.5)
    g.update(energy=0.8, floor=0.25, new_region=False, attempted_leave=True)
    assert g.pressure < 0.5
    print("       stale leave -> pressure", round(g.pressure, 3))


if __name__ == "__main__":
    test_safe_no_growth_rises()
    test_new_region_satisfies()
    test_unsafe_decays()
    test_stale_leave_decays()
    print("\n4/4 passed")
