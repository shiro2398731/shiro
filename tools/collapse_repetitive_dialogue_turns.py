"""Backup + collapse legacy repetitive dialogue turns (emergency hygiene)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.framework.dialogue import is_repetitive_text  # noqa: E402

PATH = ROOT / "data/state/dialogue_memory.json"


def collapse(text: str, limit: int = 80) -> str:
    s = str(text or "")
    if not is_repetitive_text(s) and len(s) <= 512:
        return s
    first = s.split(" / ")[0].strip()
    return (first or s[:limit])[:limit]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if not a.confirm:
        print("refuse: pass --confirm after stopping P2 and holding keeper"); return 2
    d = json.loads(PATH.read_text(encoding="utf-8"))
    changed = 0
    for row in d.get("turns", []):
        if isinstance(row, dict) and isinstance(row.get("text"), str):
            new = collapse(row["text"])
            if new != row["text"]:
                row["text"] = new; changed += 1
    if isinstance(d.get("last_output"), str):
        new = collapse(d["last_output"]); changed += int(new != d["last_output"]); d["last_output"] = new
    backup = PATH.with_name("dialogue_memory.pre_repeat_" + time.strftime("%Y%m%d_%H%M%S") + ".json")
    PATH.replace(backup)
    tmp = PATH.with_suffix(".json.tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); tmp.replace(PATH)
    print(json.dumps({"backup": str(backup), "changed": changed,
                      "bytes": PATH.stat().st_size, "turns": len(d.get("turns", [])),
                      "max_turn_text": max(len(str(t.get("text", ""))) for t in d.get("turns", [])),
                      "last_output": d.get("last_output")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
