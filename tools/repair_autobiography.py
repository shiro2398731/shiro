"""Deduplicate historically backfilled autobiography chapters.

Keeps the first chapter for an identical (goals, recent_success, last)
snapshot, writes a backup, and records removed chapters in a separate audit
file. Does not touch chapters that differ in content.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
from datetime import datetime, timezone


def dedupe_rows(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    kept: list[dict] = []
    removed: list[dict] = []
    seen: set[tuple] = set()
    for row in rows:
        key = (
            int(row.get("goals", 0)),
            int(row.get("recent_success", 0)),
            tuple(str(x) for x in (row.get("last") or [])),
        )
        if key in seen:
            removed.append(row)
            continue
        seen.add(key)
        kept.append(row)
    return kept, removed


def main() -> int:
    path = pathlib.Path("data/state/autobiography.jsonl")
    if not path.exists():
        print("no autobiography")
        return 0
    rows = [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]
    kept, removed = dedupe_rows(rows)
    if not removed:
        print("no duplicates")
        return 0
    backup = path.with_name("autobiography.pre_repair.jsonl")
    shutil.copy2(path, backup)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in kept), encoding="utf-8")
    audit = path.with_name("autobiography_repairs.jsonl")
    record = {
        "t": datetime.now(timezone.utc).isoformat(),
        "removed": [int(r.get("chapter", 0)) for r in removed],
        "kept": len(kept),
        "backup": str(backup),
    }
    with audit.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"kept={len(kept)} removed={len(removed)} backup={backup}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
