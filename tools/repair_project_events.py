"""Append missing project events for the latest project history row.

Read-only for project_history; appends only to autobiography.jsonl.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEMORY = ROOT / "data/state/dialogue_memory.json"
AUTO = ROOT / "data/state/autobiography.jsonl"


def _has(rows: list[dict], event: str, last: dict) -> bool:
    return any(
        r.get("type") == "project"
        and r.get("event") == event
        and r.get("text") == str(last.get("text", ""))
        and r.get("created") == str(last.get("created", ""))
        for r in rows)


def missing_events(history: list[dict], rows: list[dict]) -> list[dict]:
    if not history:
        return []
    last = history[-1]
    out = []
    if not _has(rows, "started", last):
        out.append({
            "type": "project", "event": "started",
            "text": str(last.get("text", "")),
            "created": str(last.get("created", "")),
            "goals": 0, "successes": 0, "failures": 0,
            "progress": 0.0,
        })
    status = str(last.get("status", "ended"))
    if not _has(rows, status, last):
        final = dict(last)
        final["type"] = "project"
        final["event"] = status
        out.append(final)
    return out


def main() -> int:
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    rows = [json.loads(x) for x in AUTO.read_text(
        encoding="utf-8").splitlines() if x.strip()] if AUTO.exists() else []
    events = missing_events(
        list(memory.get("project_history", [])), rows)
    if not events:
        print("no missing project events")
        return 0
    with AUTO.open("a", encoding="utf-8") as fh:
        for event in events:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    print(f"appended {len(events)} event(s) for "
          f"{events[0].get('text')!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
