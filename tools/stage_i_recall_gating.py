"""Stage I: recall gating by nearest/second-nearest ratio on real live member cues."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_i_recall_gating_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    attrs = d["attractors"]
    C = np.asarray([np.asarray(a["mu"], dtype=float) for a in attrs], dtype=float)
    Q = []
    own = []
    for i, a in enumerate(attrs):
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim == 2 and arr.shape[1] == C.shape[1]:
            Q.append(arr[0]); own.append(i)
    Q = np.asarray(Q); own = np.asarray(own, dtype=int)
    # nearest and second nearest among all live centroids (does not exclude own)
    D = np.sqrt(((Q[:, None, :] - C[None, :, :]) ** 2).sum(2))
    order = np.argsort(D, axis=1)
    d1 = D[np.arange(len(Q)), order[:, 0]]
    d2 = D[np.arange(len(Q)), order[:, 1]]
    top1 = order[:, 0] == own
    ratio = d2 / np.maximum(d1, 1e-12)
    # precision/coverage curve: answer only if ratio >= threshold
    gating = []
    for t in (1.0, 1.01, 1.02, 1.05, 1.1, 1.2, 1.5, 2.0):
        mask = ratio >= t
        n = int(mask.sum())
        correct = int((top1 & mask).sum())
        gating.append({"threshold_d2_over_d1": t, "answered": n,
                       "coverage": n / len(Q),
                       "correct_answered": correct,
                       "precision_answered": correct / n if n else None,
                       "unanswered": len(Q) - n,
                       "wrong_answered": int((~top1 & mask).sum())})
    summary = {
        "queries": len(Q), "candidates": len(C),
        "top1_accuracy_no_gate": float(top1.mean()),
        "top1_correct": int(top1.sum()),
        "ratio_median": float(np.median(ratio)),
        "ratio_min": float(ratio.min()), "ratio_max": float(ratio.max()),
        "gating": gating,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
