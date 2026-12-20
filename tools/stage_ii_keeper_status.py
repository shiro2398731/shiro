"""Stage II S2-65: read-only keeper/watchdog status (no live changes)."""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_keeper_status.json"


def main():
    logs = ROOT / "data/logs"
    keeper = logs / "keeper.jsonl"
    events = []
    if keeper.exists():
        with keeper.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    events.append(json.loads(line))
                except Exception:
                    pass
    hb = {}
    now = time.time()
    for tag in ("P2", "P4"):
        p = logs / f"{tag}.heartbeat"
        hb[tag] = {"exists": p.exists(),
                   "age_s": round(now - p.stat().st_mtime, 2) if p.exists() else None}
    hold = ROOT / "data/state/keeper.hold"
    src = (ROOT / "tools/keeper.py").read_text(encoding="utf-8", errors="replace")
    out = {"note": "Read-only keeper status; no restart/kill/hold/change; no LLM.",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "keeper_hold_exists": hold.exists(),
           "heartbeats": hb,
           "keeper_events_last": events[-8:],
           "keeper_has_hold_gate": "HOLD_FILE" in src and "keeper.hold" in src,
           "keeper_mentions_memory_or_workingset": ("workingset" in src.lower() or "memory" in src.lower()),
           "note_on_restart": "keeper restarts dead/stale modules; not shown to kill on high memory. Manual maintenance needs authorization."}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
