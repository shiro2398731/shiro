"""Read-only live status: build, dialogue state, latest P2/P4 lines."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "state" / "dialogue_status.json"
LOGS = ROOT / "data" / "logs"


def _heartbeats() -> dict:
    out = {}
    for name in ("P1", "P2", "P3", "P4"):
        path = LOGS / f"{name}.heartbeat"
        if not path.exists():
            out[name] = {"ok": False, "age_s": None}
            continue
        age = time.time() - path.stat().st_mtime
        out[name] = {"ok": age <= 15.0, "age_s": round(age, 2)}
    return out



def _latest(prefix: str) -> Path | None:
    rows = sorted(LOGS.glob(f"{prefix}*.log"), key=lambda p: p.stat().st_mtime)
    return rows[-1] if rows else None


def _tail(path: Path | None, n: int = 3) -> list[str]:
    if path is None or not path.exists():
        return []
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except OSError:
        return []


def main() -> int:
    status = {}
    if STATE.exists():
        try:
            status = json.loads(STATE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            status = {}
    p2 = _latest("P2")
    p4 = _latest("P4")
    out = {
        "build": status.get("build", "unknown"),
        "heartbeats": _heartbeats(),
        "last_heard": status.get("last_heard", ""),
        "last_candidate": status.get("last_candidate"),
        "last_source": status.get("last_source", ""),
        "last_ready": status.get("last_ready"),
        "last_origin": status.get("last_origin", ""),
        "last_latency_ms": status.get("last_latency_ms"),
        "last_output": status.get("last_output"),
        "spontaneous": status.get("spontaneous", 0),
        "output_errors": status.get("output_errors", 0),
        "meta_interrupts": status.get("meta_interrupts", 0),
        "shadow_sources": status.get("shadow_sources", {}),
        "archive_bytes": status.get("archive_bytes", 0),
        "concerns": status.get("concerns", 0),
        "output_pending": status.get("output_pending", 0),
        "output_pending_peak": status.get("output_pending_peak", 0),
        "output_capacity": status.get("output_capacity", 0),
        "layer_state": status.get("layer_state", {}),
        "p2_log": str(p2.name) if p2 else None,
        "p2_tail": _tail(p2, 3),
        "p4_log": str(p4.name) if p4 else None,
        "p4_tail": _tail(p4, 3),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
