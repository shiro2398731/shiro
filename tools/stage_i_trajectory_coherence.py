"""Stage I: consecutive-same-nearest run coherence of recent trajectory (read-only)."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import statistics
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_i_trajectory_coherence_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    A = d["attractors"]
    C = np.asarray([np.asarray(a["mu"], dtype=float) for a in A], dtype=float)
    Q = np.asarray(d["recent"], dtype=float)
    D = np.sqrt(((Q[:, None, :] - C[None, :, :]) ** 2).sum(2))
    tops = np.argmin(D, axis=1)
    runs = []
    start = 0
    for i in range(1, len(tops) + 1):
        if i == len(tops) or tops[i] != tops[start]:
            runs.append((start, i, int(tops[start])))
            start = i
    out = {"recent_len": len(Q), "runs": [e - s for s, e, _ in runs],
           "n_runs": len(runs), "run_top1_ids": [rid for _, _, rid in runs],
           "coherence_results": []}
    for k in (2, 4, 8):
        segs = [(s, e) for s, e, _ in runs if e - s >= k]
        ratios = []
        topids = set()
        for s, e in segs:
            S = D[s:e].mean(0)
            o = np.argsort(S)
            ratios.append(float(S[o[1]] / max(S[o[0]], 1e-12)))
            topids.add(int(o[0]))
        out["coherence_results"].append({
            "min_run": k, "segments": len(segs),
            "states_covered": sum(e - s for s, e in segs),
            "distinct_window_top1": len(topids),
            "ratio_median": statistics.median(ratios) if ratios else None,
            "ratio_ge2_fraction": (sum(r >= 2 for r in ratios) / len(ratios)) if ratios else None,
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
