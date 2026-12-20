"""Stage I: natural recent-trajectory multi-cue stability (read-only temp l5)."""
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
OUT = ROOT / "data/experiments/stage_i_trajectory_cues_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    attrs = payload["attractors"]
    C = np.asarray([np.asarray(a["mu"], dtype=float) for a in attrs], dtype=float)
    recent = np.asarray(payload["recent"], dtype=float)
    # per-state nearest centroid and distances
    D = np.sqrt(((recent[:, None, :] - C[None, :, :]) ** 2).sum(2))
    ord1 = np.argsort(D, axis=1)
    per_top1 = ord1[:, 0]
    per_ratio = D[np.arange(len(recent)), ord1[:, 1]] / np.maximum(D[np.arange(len(recent)), ord1[:, 0]], 1e-12)
    results = []
    for k in (1, 2, 4, 8):
        if len(recent) < k:
            continue
        stats = []
        for i in range(len(recent) - k + 1):
            # mean distance from each of the k cues to every candidate centroid
            S = D[i:i + k].mean(axis=0)
            o = np.argsort(S)
            d1, d2 = S[o[0]], S[o[1]]
            ratio = d2 / max(d1, 1e-12)
            stats.append((int(o[0]), float(ratio), float(d1), float(d2)))
        tops = [s[0] for s in stats]
        ratios = [s[1] for s in stats]
        # agreement with last-state nearest, and unique top1 across sliding windows
        results.append({
            "k_cues": k, "n_windows": len(stats),
            "distinct_top1_regions": len(set(tops)),
            "top1_last_window_region": tops[-1],
            "per_state_top1_distinct": len(set(per_top1.tolist())),
            "ratio_median": float(statistics.median(ratios)),
            "ratio_ge_2_fraction": float(sum(r >= 2.0 for r in ratios) / len(ratios)),
            "top1_same_as_per_state_nearest_of_last_cue_fraction": float(
                sum(t == int(per_top1[i + k - 1]) for i, t in enumerate(tops)) / len(tops)),
            "top1_matches_last_state_nearest_fraction": float(
                sum(t == int(per_top1[-1]) for t in tops) / len(tops)),
            "d1_median": float(statistics.median(s[2] for s in stats)),
        })
        print(f"k={k} windows={len(stats)} top1_distinct={results[-1]['distinct_top1_regions']} "
              f"ratio_med={results[-1]['ratio_median']:.2f} "
              f"ratio>=2={results[-1]['ratio_ge_2_fraction']:.3f} "
              f"matches_last_nn={results[-1]['top1_matches_last_state_nearest_fraction']:.3f}", flush=True)
    out = {"recent_len": len(recent), "per_state_top1_distinct": len(set(per_top1.tolist())),
           "per_state_ratio_median": float(np.median(per_ratio)),
           "per_state_ratio_ge_2_fraction": float((per_ratio >= 2.0).mean()),
           "results": results}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
