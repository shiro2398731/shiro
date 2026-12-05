"""Focus resource tests (2026-12-05)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.focus import Focus  # noqa: E402


def test_spend_recover_clamp():
    f = Focus(1.0)
    f.spend(0.25)
    assert abs(f.level - 0.75) < 1e-9
    f.recover(0.5)
    assert f.level == 1.0
    f.spend(2.0)
    assert f.level == 0.0 and not f.available()
    print("       spend/recover/clamp")


if __name__ == "__main__":
    test_spend_recover_clamp()
    print("\n1/1 passed")
