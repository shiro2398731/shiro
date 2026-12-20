"""Stage I: recall gating on shadow compact records (member reps + peak)."""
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
OUT = ROOT / "data/experiments/stage_i_shadow_recall_gating_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    rng = np.random.default_rng(777)
    rows = []; holds = []
    for a in payload["attractors"]:
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            continue
        perm = rng.permutation(len(arr))
        hold = arr[perm[0]]
        pool = arr[perm[1:]]
        rec = complete_region_record(a)
        rec["members"] = select_diverse_members(pool.tolist(), 2)
        rec["member_count"] = len(rec["members"])
        rec["member_sampling"] = "diverse_top2"
        rows.append(rec); holds.append(hold)
    # write shadow then read back from disk so gating operates on serialized records
    SHADOW.parent.mkdir(parents=True, exist_ok=True)
    with SHADOW.open("w", encoding="utf-8") as fh:
        for rec in rows:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    loaded = [json.loads(x) for x in SHADOW.read_text(encoding="utf-8").splitlines() if x.strip()]
    Q = np.asarray(holds, dtype=float)
    # score matrix (query x record): min distance to stored reps; centroid baseline separate
    S = np.empty((len(Q), len(loaded)), dtype=float)
    Sc = np.empty_like(S)
    for j, rec in enumerate(loaded):
        reps = np.asarray(rec["members"], dtype=float)
        mu = np.asarray(rec["mu"], dtype=float)
        S[:, j] = np.sqrt(((Q[:, None, :] - reps[None, :, :]) ** 2).sum(2)).min(1)
        Sc[:, j] = np.sqrt(((Q - mu) ** 2).sum(1))
    gating = []
    for name, mat in (("members", S), ("centroid", Sc)):
        order = np.argsort(mat, axis=1)
        d1 = mat[np.arange(len(Q)), order[:, 0]]
        d2 = mat[np.arange(len(Q)), order[:, 1]]
        correct = order[:, 0] == np.arange(len(Q))
        ratio = d2 / np.maximum(d1, 1e-12)
        entry = {"scorer": name, "queries": len(Q), "top1_accuracy_no_gate": float(correct.mean()),
                 "ratio_median": float(np.median(ratio)), "gating": []}
        for t in (1.0, 1.02, 1.05, 1.1, 1.2, 1.5, 2.0):
            mask = ratio >= t; n = int(mask.sum()); c = int((correct & mask).sum())
            entry["gating"].append({"threshold": t, "answered": n, "coverage": n / len(Q),
                                    "correct": c, "precision": c / n if n else None,
                                    "wrong": int((~correct & mask).sum())})
        gating.append(entry)
    out = {"rows": len(loaded), "queries": len(Q), "scorers": gating}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
