"""Manual, gated P2.log rotation. Does not touch dialogue state.

Refuses unless:
  - --confirm is passed
  - data/state/keeper.hold exists (P2 paused by keeper gate)
  - data/state/p2.lock is absent
Archives P2.log to data/logs/archive/P2-<timestamp>.log.gz and starts a new log.
Never touches data/state/dialogue_*, output/utterances, or models.
"""
from __future__ import annotations

import argparse
import gzip
import pathlib
import shutil
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / "data/logs/P2.log"
HOLD = ROOT / "data/state/keeper.hold"
LOCK = ROOT / "data/state/p2.lock"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if not a.confirm:
        print("refuse: pass --confirm after stopping P2 and creating data/state/keeper.hold")
        return 2
    if not HOLD.exists():
        print("refuse: keeper.hold missing; first pause P2 via keeper gate")
        return 2
    if LOCK.exists():
        print("refuse: p2.lock still exists; stop P2 and remove stale lock first")
        return 2
    if not LOG.exists():
        print("nothing to rotate")
        return 0
    archive = ROOT / "data/logs/archive"
    archive.mkdir(parents=True, exist_ok=True)
    dst = archive / ("P2-" + time.strftime("%Y%m%d-%H%M%S") + ".log.gz")
    with LOG.open("rb") as src, gzip.open(dst, "wb", compresslevel=6) as out:
        shutil.copyfileobj(src, out, length=1 << 20)
    # only after successful archive: replace the active log
    LOG.write_bytes(b"")
    print("archived", dst.relative_to(ROOT), "bytes", dst.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
