"""Stage I: multi-cue recall and gating on real live regions."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_i_multicue_recall_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    attrs = payload["attractors"]
    C = np.asarray([np.asarray(a["mu"], dtype=float) for a in attrs], dtype=float)
    rng = np.random.default_rng(42)
    regions = []
    for idx, a in enumerate(attrs):
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim == 2 and arr.shape[1] == C.shape[1]:
            regions.append((idx, arr))
    results = []
    for k in (1, 2, 4, 8):
        elig = [(i, arr) for i, arr in regions if len(arr) >= k + 1]
        if not elig:
            continue
        cues = []
        own = []
        for idx, arr in elig:
            perm = rng.permutation(len(arr))
            cues.append(arr[perm[:k]])
            own.append(idx)
        Qset = np.asarray(cues, dtype=float)  # (n_regions, k, dim)
        own = np.asarray(own, dtype=int)
        # mean over k cues of distance from that cue to each candidate centroid
        # shape: queries x candidates
        S = np.empty((len(own), len(C)), dtype=float)
        for ci in range(k):
            S += np.sqrt(((Qset[:, ci, None, :] - C[None, :, :]) ** 2).sum(2))
        S /= k
        order = np.argsort(S, axis=1)
        d1 = S[np.arange(len(own)), order[:, 0]]
        d2 = S[np.arange(len(own)), order[:, 1]]
        correct = order[:, 0] == own
        ratio = d2 / np.maximum(d1, 1e-12)
        gating = []
        for t in (1.0, 1.1, 1.2, 1.5, 2.0):
            mask = ratio >= t; n = int(mask.sum()); c = int((correct & mask).sum())
            gating.append({"threshold": t, "answered": n, "coverage": n / len(own),
                           "precision": c / n if n else None, "wrong": int((~correct & mask).sum())})
        res = {"k_cues": k, "eligible_regions": len(elig),
               "top1_no_gate": float(correct.mean()),
               "top5_no_gate": float(np.mean([own[i] in order[i, :5] for i in range(len(own))])),
               "ratio_median": float(np.median(ratio)), "gating": gating}
        results.append(res)
        print(f"k={k} elig={len(elig)} top1={res['top1_no_gate']:.4f} "
              f"top5={res['top5_no_gate']:.4f} ratio_med={res['ratio_median']:.2f} "
              f"T2={[g for g in gating if g['threshold'] == 2.0][0]}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
