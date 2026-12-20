"""Stage I: real live member-cue recall (read-only temp copy of l5.pkl)."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import statistics
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
L5 = ROOT / "data/state/l5.pkl"
OUT = ROOT / "data/experiments/stage_i_live_member_recall_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(L5, tmp)
    d = pickle.loads(tmp.read_bytes())
    attrs = d["attractors"]
    centroids = np.asarray([np.asarray(a["mu"], dtype=float) for a in attrs], dtype=float)
    with_members = []
    for idx, a in enumerate(attrs):
        mem = a.get("members")
        if mem:
            with_members.append((idx, a))
    # pick one deterministic cue per member-bearing region
    cues = []
    for idx, a in with_members:
        mem = a["members"]
        # Guard against weird member serialization; keep valid 128-d numeric vectors
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2 or arr.shape[1] != centroids.shape[1]:
            continue
        cues.append((idx, arr[0]))
    Q = np.asarray([c[1] for c in cues], dtype=float)
    own = np.asarray([c[0] for c in cues], dtype=int)
    scales = np.asarray([float(attrs[i].get("scale") or 1.0) for i in own], dtype=float)
    peaks = np.asarray([float(attrs[i].get("_peak_surprise", 0.0)) for i in own], dtype=float)

    def eval_candidates(cand_idx, alpha=0.0, rng=None):
        C = centroids[cand_idx]
        if alpha:
            noisy = Q + rng.normal(0.0, alpha * scales[:, None], size=Q.shape)
        else:
            noisy = Q
        D = np.sqrt(((noisy[:, None, :] - C[None, :, :]) ** 2).sum(2))
        top1 = top5 = 0
        d1 = []; d2 = []; cand_counts = []
        pos = {int(orig): j for j, orig in enumerate(cand_idx)}
        for qi in range(len(Q)):
            dist = D[qi]
            order = np.argsort(dist)
            want = pos.get(int(own[qi]))
            top1 += int(want is not None and order[0] == want)
            top5 += int(want is not None and want in order[:5])
            d1.append(float(dist[order[0]]))
            d2.append(float(dist[order[1]]) if len(order) > 1 else float("inf"))
            cand_counts.append(int((dist <= dist[order[0]] * 1.2).sum()))
        return {"n": len(Q), "top1": top1 / len(Q), "top5": top5 / len(Q),
                "d1_median": statistics.median(d1),
                "d1_min": min(d1), "d1_max": max(d1),
                "margin_median": statistics.median([b - a for a, b in zip(d1, d2)]),
                "candidates_within_1.2x_median": statistics.median(cand_counts),
                "candidates_within_1.2x_min": min(cand_counts),
                "candidates_within_1.2x_max": max(cand_counts)}

    rng = np.random.default_rng(42)
    all_idx = np.arange(len(centroids))
    member_idx = np.asarray([i for i, _ in with_members], dtype=int)
    out = {
        "live_regions": len(attrs), "regions_with_members": len(with_members),
        "valid_cues": len(Q), "cue_dim": int(Q.shape[1]),
        "member_counts_nonempty": sorted(len(a["members"]) for _, a in with_members)[:5]
                                  + ([statistics.median([len(a["members"]) for _, a in with_members])]
                                     if with_members else []),
        "all_live_candidates": {},
        "member_regions_only_candidates": {},
    }
    out["all_live_candidates"]["no_noise"] = eval_candidates(all_idx, 0.0, rng)
    out["member_regions_only_candidates"]["no_noise"] = eval_candidates(member_idx, 0.0, rng)
    for alpha in (0.02, 0.05, 0.1, 0.2):
        out["all_live_candidates"][f"noise_{alpha}_scale"] = eval_candidates(all_idx, alpha, rng)
        out["member_regions_only_candidates"][f"noise_{alpha}_scale"] = eval_candidates(member_idx, alpha, rng)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
