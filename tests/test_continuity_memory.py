r"""ContinuityMemory 测试（2026-11-29）。

Run: .\.venv\Scripts\python.exe tests\test_continuity_memory.py
"""

from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L3_memory.continuity import ContinuityMemory  # noqa: E402


def test_gap_from_last_seen() -> None:
    m = ContinuityMemory()
    t0 = dt.datetime(2026, 11, 29, 1, 0, tzinfo=dt.timezone.utc)
    r = m.observe_boot(t0, epoch=1, step=10)
    assert r["gap_s"] is None
    t1 = dt.datetime(2026, 11, 29, 3, 30, tzinfo=dt.timezone.utc)
    r = m.observe_boot(t1, epoch=2, step=20)
    assert r["gap_s"] == 2.5 * 3600, r
    assert r["epoch"] == 2 and r["step"] == 20
    print(f"       gap={r['gap_s']}s epoch={r['epoch']}")


def test_roundtrip_and_cap() -> None:
    m = ContinuityMemory()
    for i in range(40):
        m.observe_boot(dt.datetime(2026, 11, 29, i % 24, tzinfo=dt.timezone.utc),
                       epoch=i, step=i)
    d = m.to_dict()
    m2 = ContinuityMemory.from_dict(d)
    assert len(m2.boots) <= 32, len(m2.boots)
    assert m2.boots[-1]["epoch"] == 39
    assert m2.last_seen is not None, m2.last_seen
    print(f"       boots={len(m2.boots)} last_epoch={m2.boots[-1]['epoch']}")


def test_l5_payload_roundtrip() -> None:
    """断点必须随 l5 存档走，而不是只存在外部日志。"""
    from src.common import persist
    from src.L5_cognition.stream import Stream

    st = Stream(dim=16)
    st.continuity.observe_boot(dt.datetime(2026, 11, 29, 5, 0, tzinfo=dt.timezone.utc),
                               epoch=7, step=42)
    payload = persist.build_l5_payload(st)
    st2 = Stream(dim=16)
    persist.apply_l5_payload(st2, payload)
    assert len(st2.continuity.boots) == 1, st2.continuity.boots
    assert st2.continuity.boots[0]["epoch"] == 7
    print("       l5 payload carries continuity")


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {name}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
