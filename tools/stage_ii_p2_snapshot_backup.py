"""Stage II S2-66: read-only snapshot backup of small live P2 state (never modifies live files)."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIVE_FILES = [
    "data/state/l5.pkl",
    "data/state/dialogue_memory.json",
    "data/state/dialogue_status.json",
    "data/state/dialogue_memory.pre_cap_20261220_192034.json",
    "data/state/dialogue_archive_index.json",
    "data/logs/P2.heartbeat",
    "data/logs/keeper.jsonl",
]


def sha(p: pathlib.Path):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def main():
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = ROOT / "data/experiments" / f"p2_watch_backup_{stamp}"
    outdir.mkdir(parents=True, exist_ok=False)
    manifest = {"note": "Read-only copies of small live state; live files untouched; archive.jsonl (5GB) not copied; not a replacement for full backup.",
                "time": stamp, "dir": str(outdir.relative_to(ROOT)), "files": []}
    for rel in LIVE_FILES:
        p = ROOT / rel
        if not p.exists():
            manifest["files"].append({"path": rel, "exists": False}); continue
        before = sha(p)
        # Avoid copying huge files by accident; archive/index optional cap 200MB for this lightweight snapshot.
        if p.stat().st_size > 200 * 1024 * 1024:
            manifest["files"].append({"path": rel, "exists": True, "size_bytes": p.stat().st_size,
                                      "sha256": before, "copied": False,
                                      "reason": "larger than 200MB; not copied in lightweight snapshot"})
            continue
        dst = outdir / rel.replace("/", "__")
        shutil.copy2(p, dst)
        after = sha(p)
        manifest["files"].append({"path": rel, "exists": True, "size_bytes": p.stat().st_size,
                                  "sha256_before": before, "sha256_after": after,
                                  "unchanged": before == after, "copied": True,
                                  "copy": str(dst.relative_to(ROOT)), "copy_sha256": sha(dst)})
    (outdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
