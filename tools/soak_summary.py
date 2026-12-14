"""Summarize soak_watch.jsonl without modifying it."""
from __future__ import annotations

import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "data/state/soak_watch.jsonl"


def summarize(rows: list[dict], now: float | None = None) -> dict:
    now = time.time() if now is None else now
    health_bad = [r for r in rows if not (r.get("health") or {}).get("ok")]
    health_real = [r for r in health_bad if r.get("maintenance") is False]
    health_unknown = [r for r in health_bad if "maintenance" not in r]
    audit_bad = [r for r in rows if not (r.get("audit") or {}).get("ok")]
    projects = [r for r in rows if (r.get("health") or {}).get("project")]
    sources = collections.Counter(
        str((r.get("health") or {}).get("source", "unknown")) for r in rows)
    idles = [float((r.get("health") or {}).get("goal_idle_s") or 0.0)
             for r in rows]
    last_t = rows[-1].get("t") if rows else None
    stale = bool(last_t is not None and now - float(last_t) > 300.0)
    return {
        "ticks": len(rows),
        "health_failures": len(health_bad),
        "health_failures_real": len(health_real),
        "health_failures_unknown": len(health_unknown),
        "maintenance_ticks": sum(1 for r in rows if r.get("maintenance")),
        "audit_failures": len(audit_bad),
        "project_ticks": len(projects),
        "sources": dict(sources),
        "max_goal_idle_s": max(idles) if idles else 0.0,
        "first_t": rows[0].get("t") if rows else None,
        "last_t": last_t,
        "stale": stale,
    }


def main() -> int:
    rows = [json.loads(line) for line in PATH.read_text(
        encoding="utf-8").splitlines() if line.strip()] if PATH.exists() else []
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
