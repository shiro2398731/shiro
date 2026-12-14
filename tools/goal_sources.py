"""Read-only goal provenance report.

Usage:
    python tools/goal_sources.py [--json]
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEMORY = ROOT / "data/state/dialogue_memory.json"
ALLOWED = ("input", "concern", "self")


def compute(history: list[dict], window: int = 50) -> dict:
    rows = list(history)[-int(window):]
    sources = collections.Counter(
        str(r.get("source", "unknown")) for r in rows)
    eligible = collections.Counter()
    for r in rows:
        text = str(r.get("text", ""))
        if str(r.get("source", "")) in ALLOWED and text:
            eligible[(text, str(r.get("source")))] += 1
    ready = [{"text": t, "source": s, "attempts": n}
             for (t, s), n in eligible.items() if n >= 3]
    ready.sort(key=lambda x: -x["attempts"])
    recent = [
        {"text": str(r.get("text", "")),
         "source": str(r.get("source", "unknown")),
         "success": bool(r.get("success"))}
        for r in rows[-8:]
    ]
    return {
        "window": len(rows),
        "sources": dict(sources),
        "allowed_goals": sum(v for k, v in sources.items() if k in ALLOWED),
        "memory_goals": sources.get("memory", 0),
        "recall_goals": sources.get("recall", 0),
        "unknown_goals": sources.get("unknown", 0),
        "ready_projects": ready,
        "recent": recent,
    }


def main() -> int:
    data = json.loads(MEMORY.read_text(encoding="utf-8"))
    report = compute(list(data.get("goal_history", [])))
    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"window={report['window']} sources={report['sources']}")
        print(f"allowed={report['allowed_goals']} "
              f"memory={report['memory_goals']} "
              f"recall={report['recall_goals']} "
              f"unknown={report['unknown_goals']}")
        print(f"ready_projects={len(report['ready_projects'])}")
        for row in report["ready_projects"]:
            print(f"  {row['attempts']}x {row['text']} ({row['source']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
