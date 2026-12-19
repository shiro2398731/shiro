"""Checkpoint GC: keep two best persistent language modules; remove eval copies.

Only removes directories matching data/eval/chid_mlm_ft* after checking the
persistent registry has two verified modules. Never touches data/state,
data/models/language, data/models/tasks, or downloaded datasets.
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition import language_modules as lm  # noqa: E402


def main(dry: bool = False) -> dict:
    mods = lm.list_modules()
    good = sorted([m for m in mods if m["ok"]],
                  key=lambda m: m["id"], reverse=True)[:2]
    if len(good) < 2:
        raise SystemExit("refuse: fewer than two verified language modules")
    keep = {m["id"] for m in good}
    removed = 0
    dirs = []
    for p in (ROOT / "data/eval").glob("chid_mlm_ft*"):
        if not p.is_dir():
            continue
        size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        dirs.append((str(p), size))
        if not dry:
            shutil.rmtree(p)
            removed += size
    print("keep_modules", sorted(keep))
    print("removed" if not dry else "would_remove", len(dirs), "dirs",
          "bytes", removed)
    for d, n in dirs:
        print(" ", d, n)
    return {"keep": sorted(keep), "removed": removed}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    main(a.dry_run)
