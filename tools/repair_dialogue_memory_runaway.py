"""Emergency minimal repair for runaway repeated text in dialogue_memory.json.

Preserves all turn records/timestamps and all other fields; only caps overlong
`turns[].text` and `last_output` (default 512 chars). Renames the original file
to a timestamped backup in data/state/ before writing the repaired file.
Usage: python tools/repair_dialogue_memory_runaway.py --confirm
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "data/state/dialogue_memory.json"
MAX_CHARS = 512


def scan_large(obj, prefix="", min_len=10000, out=None):
    if out is None:
        out = []
    if isinstance(obj, str):
        if len(obj) > min_len:
            out.append((prefix, len(obj)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:10000]):
            scan_large(v, f"{prefix}[{i}]", min_len, out)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            scan_large(v, f"{prefix}.{k}" if prefix else str(k), min_len, out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS)
    a = ap.parse_args()
    if not a.confirm:
        print("refuse: pass --confirm after stopping P2 and keeping keeper.hold")
        return 2
    if not PATH.exists():
        print("missing", PATH); return 2
    raw = PATH.read_text(encoding="utf-8")
    d = json.loads(raw)
    before = len(raw.encode("utf-8"))
    other_large_before = [x for x in scan_large(d) if not (x[0].startswith("turns[") or x[0] == "last_output")]
    turns = d.get("turns") or []
    lens_before = sorted((len(str(t.get("text", ""))) for t in turns if isinstance(t, dict)), reverse=True)[:5]
    for t in turns:
        if isinstance(t, dict) and isinstance(t.get("text"), str) and len(t["text"]) > a.max_chars:
            t["text"] = t["text"][:a.max_chars]
    if isinstance(d.get("last_output"), str) and len(d["last_output"]) > a.max_chars:
        d["last_output"] = d["last_output"][:a.max_chars]
    backup = PATH.with_name("dialogue_memory.pre_cap_" + time.strftime("%Y%m%d_%H%M%S") + ".json")
    PATH.replace(backup)
    tmp = PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tmp.replace(PATH)
    after = PATH.stat().st_size
    d2 = json.loads(PATH.read_text(encoding="utf-8"))
    print(json.dumps({
        "backup": str(backup), "bytes_before": before, "bytes_after": after,
        "turns_before": len(turns), "turns_after": len(d2.get("turns") or []),
        "largest_turn_texts_before": lens_before,
        "largest_turn_texts_after": sorted((len(str(t.get("text", ""))) for t in d2.get("turns") or []), reverse=True)[:5],
        "other_large_strings_before": other_large_before,
        "other_large_strings_after": [x for x in scan_large(d2) if not (x[0].startswith("turns[") or x[0] == "last_output")],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
