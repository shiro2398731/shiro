"""Remove wrong-identity ('小灯') turns from her memory and archive.

The coding assistant persona is 小灯; the lifeform is 爱莉希雅/爱莉. Text
containing 小灯 must not become her remembered self-description.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "data" / "state" / "dialogue_memory.json"
ARCHIVE = ROOT / "data" / "state" / "dialogue_archive.jsonl"
BAD = "小灯"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    changed = []
    if MEM.exists():
        data = json.loads(MEM.read_text(encoding="utf-8"))
        rows = list(data.get("turns") or [])
        kept = [r for r in rows if BAD not in str(r.get("text", ""))]
        changed.append(("memory", len(rows), len(kept), MEM))
        if args.apply and len(kept) != len(rows):
            shutil.copy2(MEM, MEM.with_suffix(".bad_identity.json"))
            data["turns"] = kept
            heard = [r["text"] for r in kept if r.get("role") == "heard"]
            said = [r["text"] for r in kept if r.get("role") == "said"]
            data["last_heard"] = heard[-1] if heard else ""
            data["last_output"] = said[-1] if said else ""
            MEM.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    if ARCHIVE.exists():
        lines = ARCHIVE.read_text(encoding="utf-8", errors="replace").splitlines()
        kept = [ln for ln in lines if BAD not in ln]
        changed.append(("archive", len(lines), len(kept), ARCHIVE))
        if args.apply and len(kept) != len(lines):
            shutil.copy2(ARCHIVE, ARCHIVE.with_suffix(".bad_identity.jsonl"))
            ARCHIVE.write_text("\n".join(kept) + ("\n" if kept else ""),
                               encoding="utf-8")
    for name, before, after, path in changed:
        print(f"{name}: {before} -> {after} ({path})")
    if not args.apply:
        print("dry-run; pass --apply to write")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
