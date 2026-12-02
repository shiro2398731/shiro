r"""VSA 关系编码测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.vsa import BipolarVSA, SituationCode  # noqa: E402


def test_bind_is_self_inverse():
    v = BipolarVSA(dim=256, seed=1)
    a, b = v.vector(), v.vector()
    assert np.array_equal(v.bind(v.bind(a, b), b), a)
    print("       bind self-inverse")


def test_place_decodes_from_bundle():
    v = BipolarVSA(dim=1024, seed=2)
    s = SituationCode(v)
    place = v.vector()
    safe, grow = v.vector(), v.vector()
    code = s.encode(place=place, safe=safe, grow=grow)
    # 解绑 place 后，与原 filler 的相关应明显高于随机。
    rec = s.decode(code, "place")
    assert v.similarity(rec, place) > 0.4
    assert v.similarity(rec, v.vector()) < 0.2
    print("       place decoded:", round(v.similarity(rec, place), 3))


def test_safe_and_grow_both_present():
    v = BipolarVSA(dim=2048, seed=3)
    s = SituationCode(v)
    place = v.vector()
    safe, grow = v.vector(), v.vector()
    code = s.encode(place=place, safe=safe, grow=grow)
    assert v.similarity(s.decode(code, "safe"), safe) > 0.4
    assert v.similarity(s.decode(code, "grow"), grow) > 0.4
    print("       safe/grow both retained")


if __name__ == "__main__":
    test_bind_is_self_inverse()
    test_place_decodes_from_bundle()
    test_safe_and_grow_both_present()
    print("\n3/3 passed")
