"""Remove probe/test turns from dialogue memory. Dry-run by default."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "data" / "state" / "dialogue_memory.json"
PROBE_PREFIXES = ("长聊", "压力", "回合", "探针")


def _is_probe(text: str) -> bool:
    text = str(text or "")
    if any(text.startswith(p) for p in PROBE_PREFIXES):
        return True
    digits = "".join(ch for ch in text if ch.isdigit())
    return bool(text) and len(digits) == len(text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not MEM.exists():
        print("no memory file")
        return 2
    data = json.loads(MEM.read_text(encoding="utf-8"))
    rows = list(data.get("turns") or [])
    kept = [r for r in rows if not _is_probe(r.get("text", ""))]
    print(f"turns={len(rows)} kept={len(kept)} removed={len(rows)-len(kept)}")
    if not args.apply:
        print("dry-run; pass --apply to write")
        return 0
    backup = MEM.with_suffix(".before_cleanup.json")
    shutil.copy2(MEM, backup)
    data["turns"] = kept
    heard = [r.get("text", "") for r in kept if r.get("role") == "heard"]
    said = [r.get("text", "") for r in kept if r.get("role") == "said"]
    data["last_heard"] = heard[-1] if heard else ""
    data["last_output"] = said[-1] if said else ""
    data["last_source"] = "cleanup"
    MEM.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"backup={backup}")
    print(f"wrote={MEM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
