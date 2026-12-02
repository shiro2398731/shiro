r"""显著度算子测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.salience import product_salience  # noqa: E402


def test_product_zero_factor():
    assert product_salience(1.0, 0.0, 1.0) == 0.0
    assert product_salience(1.0, 0.5, 1.0) > 0.4
    print("       zero factor kills salience")


def test_contrast_monotone():
    vals = [product_salience(0.2, 0.2, 0.2, arousal_gain=2.0),
            product_salience(0.5, 0.5, 0.5, arousal_gain=2.0),
            product_salience(0.9, 0.9, 0.9, arousal_gain=2.0)]
    assert vals[0] < vals[1] < vals[2]
    print("       contrast monotone", [round(v, 3) for v in vals])


if __name__ == "__main__":
    test_product_zero_factor()
    test_contrast_monotone()
    print("\n2/2 passed")
