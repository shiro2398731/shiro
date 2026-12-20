"""Stage I offline recall feasibility study on the real folded notebook.

Read-only: reads data/memory/folded.jsonl and a temp copy of l5.pkl.
No live state is written; no runtime recall is wired in.
"""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import statistics
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOLDED = ROOT / "data/memory/folded.jsonl"
L5 = ROOT / "data/state/l5.pkl"
OUT = ROOT / "data/experiments/stage_i_notebook_recall_results.json"


def main():
    mus = []
    scales = []
    rows = 0
    missing_peak = 0
    members_none = 0
    uids = set()
    with FOLDED.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            rows += 1
            if r.get("_peak_surprise") is None:
                missing_peak += 1
            if r.get("members") is None:
                members_none += 1
            uids.add(r.get("uid"))
            mus.append(np.asarray(r["mu"], dtype=float))
            scales.append(float(r.get("scale") or 1.0))
    F = np.asarray(mus, dtype=float)
    S = np.asarray(scales, dtype=float)
    rng = np.random.default_rng(2)
    recall = []
    for alpha in (0.0, 0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05):
        idx = rng.choice(len(F), 200, replace=False)
        top1 = top5 = 0
        for i in idx:
            q = F[i] + rng.normal(0.0, alpha * S[i], size=F.shape[1])
            dd = ((F - q) ** 2).sum(1)
            ord5 = np.argpartition(dd, 5)[:5]
            ord5 = ord5[np.argsort(dd[ord5])]
            top1 += int(ord5[0] == i)
            top5 += int(i in ord5)
        recall.append({"noise_alpha_scale": alpha, "top1": top1 / len(idx),
                       "top5": top5 / len(idx), "n_queries": len(idx)})
    # live recent states as realistic cues (no labels; measure ambiguity)
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(L5, tmp)
    payload = pickle.loads(tmp.read_bytes())
    Q = np.asarray(payload["recent"], dtype=float)
    D = np.sqrt(((Q[:, None, :] - F[None, :, :]) ** 2).sum(2))
    order = np.argsort(D, axis=1)
    d1 = D[np.arange(len(Q)), order[:, 0]]
    d2 = D[np.arange(len(Q)), order[:, 1]]
    candidate_counts = {}
    for mult in (1.05, 1.1, 1.2, 1.5):
        counts = [int((D[i] <= d1[i] * mult).sum()) for i in range(len(Q))]
        candidate_counts[str(mult)] = {"median": statistics.median(counts),
                                       "min": min(counts), "max": max(counts)}
    out = {
        "notebook": {"rows": rows, "unique_uids": len(uids),
                     "missing_peak_surprise": missing_peak,
                     "members_none": members_none,
                     "mu_dim": int(F.shape[1]), "scale_median": float(np.median(S))},
        "centroid_self_recall": recall,
        "live_recent_cues": {
            "n": len(Q), "nearest_dist_min": float(d1.min()),
            "nearest_dist_median": float(np.median(d1)),
            "nearest_dist_max": float(d1.max()),
            "margin_median": float(np.median(d2 - d1)),
            "d2_over_d1_median": float(np.median(d2 / d1)),
            "candidates_within_nearest_times": candidate_counts,
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
