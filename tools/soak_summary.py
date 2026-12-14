"""Summarize soak_watch.jsonl without modifying it."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "data/state/soak_watch.jsonl"


def summarize(rows: list[dict]) -> dict:
    health_bad = [r for r in rows if not (r.get("health") or {}).get("ok")]
    audit_bad = [r for r in rows if not (r.get("audit") or {}).get("ok")]
    projects = [r for r in rows if (r.get("health") or {}).get("project")]
    sources = collections.Counter(
        str((r.get("health") or {}).get("source", "unknown")) for r in rows)
    idles = [float((r.get("health") or {}).get("goal_idle_s") or 0.0)
             for r in rows]
    return {
        "ticks": len(rows),
        "health_failures": len(health_bad),
        "audit_failures": len(audit_bad),
        "project_ticks": len(projects),
        "sources": dict(sources),
        "max_goal_idle_s": max(idles) if idles else 0.0,
        "first_t": rows[0].get("t") if rows else None,
        "last_t": rows[-1].get("t") if rows else None,
    }


def main() -> int:
    rows = [json.loads(line) for line in PATH.read_text(
        encoding="utf-8").splitlines() if line.strip()] if PATH.exists() else []
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
