"""Guard against accidentally restoring an older live L5 (2026-12-05).

Reads the current l5 step count and compares it with the last known maximum.
If it went backwards, alarm and exit 1; if forward, update the guard file.
Read-only with respect to l5; only the guard JSON is written.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

LIVE = pathlib.Path("data/state/l5.pkl")
GUARD = pathlib.Path("data/state/live_step_guard.json")


def main() -> int:
    st = Stream()
    if not persist.load_l5(st, name=LIVE.name):
        print("ALARM: no readable l5")
        return 1
    step = int(getattr(st, "_step_count", 0))
    old = None
    if GUARD.exists():
        try:
            old = int(json.loads(GUARD.read_text(encoding="utf-8"))["max_step"])
        except (ValueError, KeyError, TypeError):
            old = None
    print("live_step", step, "guard", old)
    if old is not None and step < old:
        print(f"ALARM: live went backwards {old} -> {step}")
        return 1
    GUARD.write_text(json.dumps({"max_step": step}), encoding="utf-8")
    print("guard updated", step)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
