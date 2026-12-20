"""Stage I: shadow compact-notebook file on real-live snapshot (sandbox only).

Reads a temp copy of l5.pkl; writes ONLY data/experiments/stage_i_shadow_notebook.jsonl.
Never touches data/state/l5.pkl, data/memory/folded.jsonl, ExternalMemory or terrain.
"""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.memory_research import complete_region_record, select_diverse_members  # noqa: E402

SHADOW = ROOT / "data/experiments/stage_i_shadow_notebook.jsonl"
OUT = ROOT / "data/experiments/stage_i_shadow_notebook_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    attrs = payload["attractors"]
    rng = np.random.default_rng(777)
    rows = []
    queries = []
    for a in attrs:
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            continue
        perm = rng.permutation(len(arr))
        hold = arr[perm[0]]
        pool = arr[perm[1:]]
        rec = complete_region_record(a)  # dict-capable; keeps peak/mu/etc
        rec["members"] = select_diverse_members(pool.tolist(), 2)
        rec["member_count"] = len(rec["members"])
        rec["member_sampling"] = "diverse_top2"
        rows.append(rec)
        queries.append((rec["uid"], hold))
    SHADOW.parent.mkdir(parents=True, exist_ok=True)
    with SHADOW.open("w", encoding="utf-8") as fh:
        for rec in rows:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    # read it back from disk (not from memory lists)
    loaded = []
    with SHADOW.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                loaded.append(json.loads(line))
    assert len(loaded) == len(rows)
    # recall: held-out member -> nearest region by min distance to stored reps;
    # and centroid baseline.
    top1 = top5 = ctop1 = ctop5 = 0
    for k, (uid, q) in enumerate(queries):
        ds = []
        dc = []
        for rec in loaded:
            reps = np.asarray(rec["members"], dtype=float)
            ds.append(float(np.sqrt(((reps - q) ** 2).sum(1)).min()))
            mu = np.asarray(rec["mu"], dtype=float)
            dc.append(float(np.sqrt(((mu - q) ** 2).sum())))
        o = np.argsort(ds); oc = np.argsort(dc)
        top1 += int(o[0] == k); top5 += int(k in o[:5])
        ctop1 += int(oc[0] == k); ctop5 += int(k in oc[:5])
    n = len(queries)
    result = {
        "shadow_path": str(SHADOW.relative_to(ROOT)), "rows": len(loaded),
        "shadow_json_bytes": SHADOW.stat().st_size,
        "bytes_per_row": SHADOW.stat().st_size / max(1, len(loaded)),
        "peak_present": sum(rec.get("_peak_surprise") is not None for rec in loaded),
        "reps_present": sum(bool(rec.get("members")) for rec in loaded),
        "mean_reps": sum(len(rec.get("members") or []) for rec in loaded) / max(1, len(loaded)),
        "heldout_member_recall_top1": top1 / max(1, n),
        "heldout_member_recall_top5": top5 / max(1, n),
        "centroid_recall_top1": ctop1 / max(1, n),
        "centroid_recall_top5": ctop5 / max(1, n),
        "unique_uids": len({r["uid"] for r in loaded}),
        "live_folded_untouched": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("saved", SHADOW, OUT)


if __name__ == "__main__":
    main()
