"""Append missing final event for the latest project history row.

Read-only for project_history; appends only to autobiography.jsonl.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEMORY = ROOT / "data/state/dialogue_memory.json"
AUTO = ROOT / "data/state/autobiography.jsonl"


def missing_final(history: list[dict], rows: list[dict]) -> dict | None:
    if not history:
        return None
    last = history[-1]
    status = str(last.get("status", "ended"))
    text = str(last.get("text", ""))
    created = str(last.get("created", ""))
    for row in rows:
        if (row.get("type") == "project"
                and row.get("event") == status
                and row.get("text") == text
                and row.get("created") == created):
            return None
    out = dict(last)
    out["type"] = "project"
    out["event"] = status
    return out


def main() -> int:
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    rows = [json.loads(x) for x in AUTO.read_text(
        encoding="utf-8").splitlines() if x.strip()] if AUTO.exists() else []
    event = missing_final(list(memory.get("project_history", [])), rows)
    if event is None:
        print("no missing final event")
        return 0
    with AUTO.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    print(f"appended {event.get('status')} for {event.get('text')!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
