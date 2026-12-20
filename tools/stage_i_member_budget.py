"""Stage I: member storage budget allocation study (read-only temp l5)."""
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
OUT = ROOT / "data/experiments/stage_i_member_budget_results.json"


def distances(a, b):
    a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
    return np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(2))


def diverse_reps(pool, r):
    n = len(pool)
    r = min(r, n)
    if r <= 0:
        return pool[:0]
    d = distances(pool, pool)
    chosen = [int(np.argmin(d.sum(1)))]
    while len(chosen) < r:
        cand = [i for i in range(n) if i not in chosen]
        chosen.append(max(cand, key=lambda i: min(d[i, c] for c in chosen)))
    return pool[chosen]


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(L5, tmp)
    d = pickle.loads(tmp.read_bytes())
    attrs = d["attractors"]
    regions = []
    for idx, a in enumerate(attrs):
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2:
            continue
        regions.append({"idx": idx, "centroid": np.asarray(a["mu"], dtype=float),
                        "members": arr, "peak": float(a.get("_peak_surprise", 0.0)),
                        "last": int(a.get("_last_seen_step", 0))})
    rng = np.random.default_rng(42)
    # fixed hold-out one member per region; pool is the rest
    for reg in regions:
        n = len(reg["members"])
        perm = rng.permutation(n)
        reg["query"] = reg["members"][perm[0]]
        reg["pool"] = reg["members"][perm[1:]]
    eligible = [reg for reg in regions if len(reg["pool"]) > 0]
    peaks = np.asarray([r["peak"] for r in eligible])
    high_idx = set(np.argsort(-peaks, kind="stable")[:max(1, len(peaks) // 4)].tolist()) if len(peaks) else set()
    high_thresh = float(np.min([peaks[i] for i in high_idx])) if high_idx else 0.0
    out = {"regions_with_members": len(regions), "eligible": len(eligible),
           "high_peak_threshold": high_thresh, "budgets": []}
    for budget in (256, 512, 1024, 2048):
        for priority in ("peak", "recent", "random"):
            if priority == "peak":
                order = sorted(range(len(eligible)), key=lambda i: (-eligible[i]["peak"], i))
            elif priority == "recent":
                order = sorted(range(len(eligible)), key=lambda i: (-eligible[i]["last"], i))
            else:
                order = list(rng.permutation(len(eligible)))
            saved = []
            used = 0
            r_target = 2
            for i in order:
                reg = eligible[i]
                r = min(r_target, len(reg["pool"]))
                if used + r > budget:
                    continue
                reps = diverse_reps(reg["pool"], r)
                if len(reps) == 0:
                    continue
                saved.append((i, reps)); used += len(reps)
            if not saved:
                continue
            saved_idx = [i for i, _ in saved]
            Q = np.asarray([eligible[i]["query"] for i in saved_idx])
            # score each query against each saved region's stored reps (min distance)
            scores = np.empty((len(Q), len(saved)), dtype=float)
            for j, (i, reps) in enumerate(saved):
                scores[:, j] = distances(Q, reps).min(1)
            ords = np.argsort(scores, axis=1)
            top1 = float(np.mean([ords[k, 0] == k for k in range(len(Q))]))
            top5 = float(np.mean([k in ords[k, :5] for k in range(len(Q))]))
            high_saved = [k for k, (i, _) in enumerate(saved) if i in high_idx]
            high_top1 = (float(np.mean([ords[k, 0] == k for k in high_saved]))
                         if high_saved else None)
            # fair cross-policy metric: all eligible queries searched only among saved regions
            Qall = np.asarray([r["query"] for r in eligible])
            scores_all = np.empty((len(Qall), len(saved)), dtype=float)
            for j, (i, reps) in enumerate(saved):
                scores_all[:, j] = distances(Qall, reps).min(1)
            ords_all = np.argsort(scores_all, axis=1)
            top1_all = float(np.mean([ords_all[k, 0] == k for k in range(len(Qall))]))
            top5_all = float(np.mean([k in ords_all[k, :5] for k in range(len(Qall))]))
            high_all_top1 = (float(np.mean([ords_all[k, 0] == k for k in high_idx]))
                             if high_idx else 0.0)
            out["budgets"].append({
                "budget_members": budget, "priority": priority, "r_target": r_target,
                "saved_regions": len(saved), "used_members": used,
                "coverage_of_eligible": len(saved) / len(eligible),
                "top1_saved": top1, "top5_saved": top5,
                "top1_all_queries_among_saved": top1_all,
                "top5_all_queries_among_saved": top5_all,
                "high_peak_saved_queries": len(high_saved),
                "high_peak_top1": high_top1,
                "high_peak_top1_all_queries": high_all_top1,
                "high_peak_coverage": len(high_saved) / max(1, len(high_idx)),
                "raw_bytes_float32": used * 128 * 4,
                "mean_query_dist_to_own_reps": float(np.mean([scores[k, k] for k in range(len(Q))])),
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for row in out["budgets"]:
        print(f"B={row['budget_members']:4d} {row['priority']:7s} saved={row['saved_regions']:3d} "
              f"cov={row['coverage_of_eligible']:.3f} top1={row['top1_saved']:.4f} top5={row['top5_saved']:.4f} "
              f"highTop1={row['high_peak_top1']} highCov={row['high_peak_coverage']:.3f} "
              f"bytes={row['raw_bytes_float32']}")
    print("saved", OUT)


if __name__ == "__main__":
    main()
