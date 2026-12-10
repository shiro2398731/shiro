"""Assert the existing L3/L4/L8 wiring in L5 Stream (not a full behavior test)."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.heard import HeardMemory  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def test_heard_record_perturbs_stream():
    st = Stream(dim=8)
    st.calibrate(np.zeros((1, st.D)))
    before = np.asarray(st._st.x, dtype=float).copy()
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "heard.jsonl"
        assert st.poll_heard(str(path)) == 0  # prime offset at EOF
        HeardMemory(path).append("妈妈抱抱", source="test")
        n = st.poll_heard(str(path))
    assert n == 1
    assert st._last_heard == "妈妈抱抱"
    after = np.asarray(st._st.x, dtype=float)
    assert not np.allclose(before, after)
    print("       heard perturbed Stream:", n, st._last_heard)


def test_stream_has_layer_wiring():
    st = Stream(dim=8)
    assert hasattr(st, "drive")
    assert hasattr(st, "regulation")
    assert hasattr(st, "identity")
    assert hasattr(st, "consolidator")
    assert hasattr(st, "poll_heard")
    print("       Stream wiring: drive/regulation/identity/consolidator/heard")


def test_drive_regulation_identity_run():
    st = Stream(dim=8)
    st.calibrate(np.zeros((1, st.D)))
    st.landscape.set_noise_amplitude(0.02)
    for _ in range(8):
        st.step()
    ss = st.landscape.state_space
    tilt = st.drive.deflection(ss, st.graph)
    factors = st.regulation.factors(ss)
    core = st.identity.observe(st.graph)
    assert tilt is None or hasattr(tilt, "shape")
    assert factors is not None
    assert core is not None
    print("       L4/L8 ran: factors", len(factors))


if __name__ == "__main__":
    test_stream_has_layer_wiring()
    test_heard_record_perturbs_stream()
    test_drive_regulation_identity_run()
    print("\n3/3 passed")
