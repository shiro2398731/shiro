"""Focus resource tests (2026-12-05)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.focus import Focus  # noqa: E402
from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
import pathlib as _p  # noqa: E402


def test_spend_recover_clamp():
    f = Focus(1.0)
    f.spend(0.25)
    assert abs(f.level - 0.75) < 1e-9
    f.recover(0.5)
    assert f.level == 1.0
    f.spend(2.0)
    assert f.level == 0.0 and not f.available()
    print("       spend/recover/clamp")


def test_focus_persists():
    fx = _p.Path("data/state/l5_test_fixture.pkl")
    if not fx.exists():
        fx = _p.Path("data/state/l5.pkl")
    st = Stream()
    assert persist.load_l5(st, name=fx.name)
    st.use_focus = True
    st.focus.level = 0.42
    payload = persist.build_l5_payload(st)
    other = Stream()
    persist.apply_l5_payload(other, payload)
    assert abs(other.focus.level - 0.42) < 1e-9
    print("       focus roundtrip", other.focus.level)


if __name__ == "__main__":
    test_spend_recover_clamp()
    test_focus_persists()
    print("\n2/2 passed")
