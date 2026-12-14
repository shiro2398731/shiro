"""Append health/audit snapshots during a soak window.

Usage:
    python tools/soak_watch.py --minutes 250 --interval 120
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.p2_health import STATUS, check  # noqa: E402
from tools.project_audit import audit  # noqa: E402

MEMORY = ROOT / "data/state/dialogue_memory.json"
OUT = ROOT / "data/state/soak_watch.jsonl"


def tick() -> dict:
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    health = check(time.time() - STATUS.stat().st_mtime, 90.0)
    health.update({
        "build": status.get("build"),
        "project": (status.get("project") or {}).get("text", ""),
        "gate": (status.get("project_gate") or {}).get("reason", ""),
        "blocked": status.get("goal_next_blocked", ""),
        "active": status.get("active_goal_text", ""),
        "source": status.get("active_goal_source", ""),
        "goal_total": status.get("goal_total"),
        "goal_idle_s": status.get("goal_idle_s"),
        "output_errors": status.get("output_errors"),
    })
    maintenance = ((ROOT / "data/state/suite.lock").exists()
                   or (ROOT / "data/state/keeper.hold").exists())
    return {"t": time.time(), "health": health,
            "maintenance": maintenance, "audit": audit(status, memory)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=250.0)
    parser.add_argument("--interval", type=float, default=120.0)
    args = parser.parse_args()
    deadline = time.time() + args.minutes * 60.0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    while time.time() < deadline:
        try:
            row = tick()
            with OUT.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            h = row["health"]
            print(f"{time.strftime('%H:%M:%S')} ok={h['ok']} "
                  f"active={h['active']!r} source={h['source']!r} "
                  f"project={h['project']!r} gate={h['gate']!r}",
                  flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"soak tick failed: {exc}", flush=True)
        time.sleep(max(10.0, args.interval))
    return 0


if __name__ == "__main__":
    sys.exit(main())
