"""Read-only observer for the live cognitive state (2026-12-10).

It never writes state and never calls the cognitive cycle. Use it while P2/P4
are running to see step count, unresolved/resolved concerns and last expression.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

STATE = Path("data/state/cognitive_cycle.json")


def snapshot() -> dict:
    if not STATE.exists():
        return {"ok": False, "reason": "missing state"}
    try:
        data = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"ok": False, "reason": f"unreadable: {exc}"}
    concerns = data.get("concerns") or {}
    unresolved = [c for c in concerns.values()
                  if not bool(c.get("resolved", False))]
    return {
        "ok": True,
        "step": int(data.get("step_count", 0)),
        "unresolved": len(unresolved),
        "resolved": len(concerns) - len(unresolved),
        "concern_ids": [str(c.get("id")) for c in unresolved],
        "tensions": [round(float(c.get("tension", 0.0)), 3)
                     for c in unresolved],
        "last_express_step": data.get("last_express_step"),
        "last_action": data.get("last_action"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--duration", type=float, default=0.0,
                    help="0 means until interrupted")
    args = ap.parse_args()
    start = time.monotonic()
    while True:
        snap = snapshot()
        print(json.dumps(snap, ensure_ascii=False), flush=True)
        if args.once:
            return 0
        if args.duration > 0 and time.monotonic() - start >= args.duration:
            return 0
        time.sleep(max(0.2, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
