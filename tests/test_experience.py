r"""E1 账本测试（2026-12-02）。"""

from __future__ import annotations

import os
import sys
import tempfile
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L3_memory.experience import ExperienceLedger  # noqa: E402


def _pre(step=1, uid=10, energy=0.8, tsum=100.0):
    return {"step": step, "uid": uid, "energy": energy,
            "tension_sum": tsum, "tension_max": tsum,
            "attention": 1.0, "leave_target": None}


def test_append_computes_outcome():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "ledger.jsonl"
        led = ExperienceLedger(p)
        rec = led.append(_pre(), _pre(step=2, uid=11, energy=0.7, tsum=90.0),
                         action="leave", heard="在吗")
        assert rec["outcome"]["energy_delta"] == -0.1
        assert rec["outcome"]["tension_delta"] == -10.0
        assert rec["outcome"]["transition"] is True
        assert rec["heard"] == "在吗"
        print("       outcome deltas/transition ok")


def test_read_roundtrip_and_limit():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "ledger.jsonl"
        led = ExperienceLedger(p)
        for i in range(3):
            led.append(_pre(step=i), _pre(step=i + 1, uid=10 + i),
                       action="hold")
        rows = led.read()
        assert len(rows) == 3 and rows[-1]["pre"]["step"] == 2
        assert len(led.read(limit=2)) == 2
        print("       read/limit ok")


if __name__ == "__main__":
    test_append_computes_outcome()
    test_read_roundtrip_and_limit()
    print("\n2/2 passed")
