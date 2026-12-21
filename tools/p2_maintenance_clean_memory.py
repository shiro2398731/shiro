"""2026-12-21 one-off P2 maintenance cleanup (authorized by mom).

Must be run while P2 is stopped and keeper.hold exists. Does NOT touch
dialogue_archive.jsonl (5GB evidence), l5.pkl, p2_runner.json or source files.
Backs up/verifies required backup already exists. Rewrites only:
  data/state/dialogue_memory.json  (clear polluted working memory/goals)
  data/state/dialogue_archive_index.json (small cleared marker -> no old recall)
Use --apply to write; default dry-run prints the plan.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BK = ROOT / "data/backups/p2_repair_20261221_1029"
MEM = ROOT / "data/state/dialogue_memory.json"
IDX = ROOT / "data/state/dialogue_archive_index.json"
HOLD = ROOT / "data/state/keeper.hold"
MARKER = {"__archive_index_cleared_20261221__": []}


def sha(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def atomic_write(path: pathlib.Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not HOLD.exists():
        print("REFUSE: keeper.hold must exist (P2 in maintenance hold)"); return 2
    if not (BK / "manifest.json").exists():
        print("REFUSE: backup manifest missing"); return 2
    before = json.loads(MEM.read_text(encoding="utf-8"))
    report = {"time": datetime.datetime.now().isoformat(timespec="seconds"),
              "backup_dir": str(BK.relative_to(ROOT)), "archive_untouched": True,
              "memory_before": {k: (len(before.get(k, [])) if isinstance(before.get(k), list) else before.get(k))
                                for k in ("turns","evicted_rows","anchors","consolidated","self_output_history","goal_history","active_goal","last_output")},
              "index_before_size": IDX.stat().st_size, "index_before_sha256": sha(IDX)}
    clean = dict(before)
    for k in ("turns", "evicted_rows", "anchors", "consolidated",
              "self_output_history", "goal_history", "project_history"):
        clean[k] = []
    clean["memory_outcomes"] = {}
    clean["active_goal"] = {}
    clean["project"] = {}
    clean["project_cooldown"] = 0
    clean["project_gate"] = {}
    clean["goal_streak"] = {}
    clean["goal_selection_diag"] = {}
    clean["last_output"] = ""
    clean["last_source"] = ""
    # preserve counters/history totals and remaining semantic/action learned maps
    clean["repair_note"] = "2026-12-21 maintenance: old working-memory queues/goals cleared; archive evidence preserved in backup+archive file"
    report["memory_after"] = {k: (len(clean.get(k, [])) if isinstance(clean.get(k), list) else clean.get(k))
                              for k in ("turns","evicted_rows","anchors","consolidated","self_output_history","goal_history","active_goal","last_output")}
    report["goal_total_kept"] = clean.get("goal_total")
    report["memory_reinforcements_kept"] = clean.get("memory_reinforcements")
    if not args.apply:
        print(json.dumps(report, ensure_ascii=False, indent=2)); print("DRY-RUN only; pass --apply"); return 0
    atomic_write(MEM, json.dumps(clean, ensure_ascii=False).encode("utf-8"))
    atomic_write(IDX, json.dumps(MARKER, ensure_ascii=False).encode("utf-8"))
    report["memory_after_size"] = MEM.stat().st_size
    report["memory_after_sha256"] = sha(MEM)
    report["index_after_size"] = IDX.stat().st_size
    report["index_after_sha256"] = sha(IDX)
    report["archive_size_bytes"] = (ROOT / "data/state/dialogue_archive.jsonl").stat().st_size
    out = ROOT / "data/experiments/p2_repair_20261221_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
