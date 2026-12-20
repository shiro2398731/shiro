"""Stage I: representative member sampling vs recall (read-only temp l5)."""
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
OUT = ROOT / "data/experiments/stage_i_member_sampling_results.json"


def distances(a, b):
    a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
    return np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(2))


def choose_reps(pool, r, strategy, rng, centroid=None):
    n = len(pool)
    if strategy == "random":
        return pool[rng.choice(n, size=r, replace=False)]
    if strategy == "central":
        if centroid is None:
            raise ValueError("central needs centroid")
        cd = ((np.asarray(pool, dtype=float) - np.asarray(centroid, dtype=float)) ** 2).sum(1)
        return pool[np.argsort(cd, kind="stable")[:r]]
    d = distances(pool, pool)
    med = int(np.argmin(d.sum(1)))
    if strategy == "diverse":
        chosen = [med]
        while len(chosen) < r:
            cand = [i for i in range(n) if i not in chosen]
            far = max(cand, key=lambda i: min(d[i, c] for c in chosen))
            chosen.append(far)
        return pool[chosen]
    raise ValueError(strategy)


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(L5, tmp)
    payload = pickle.loads(tmp.read_bytes())
    attrs = payload["attractors"]
    centroids = np.asarray([np.asarray(a["mu"], dtype=float) for a in attrs], dtype=float)
    regions = []
    for idx, a in enumerate(attrs):
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim == 2 and arr.shape[1] == centroids.shape[1]:
            regions.append({"idx": idx, "centroid": centroids[idx], "members": arr,
                            "peak": float(a.get("_peak_surprise", 0.0))})
    counts = [len(r["members"]) for r in regions]
    out = {
        "regions_with_members": len(regions),
        "member_count_distribution": {
            "min": min(counts), "median": statistics.median(counts), "max": max(counts),
            "ge2": sum(c >= 2 for c in counts), "ge3": sum(c >= 3 for c in counts),
            "ge5": sum(c >= 5 for c in counts), "ge9": sum(c >= 9 for c in counts),
        },
        "results": [],
    }
    rng = np.random.default_rng(42)
    for r in (1, 2, 4, 8):
        elig = [reg for reg in regions if len(reg["members"]) >= r + 1]
        if not elig:
            continue
        # one fixed held-out query per eligible region, consistent across strategies
        queries = []; pools = []
        for reg in elig:
            mem = reg["members"]
            perm = rng.permutation(len(mem))
            queries.append(mem[perm[0]])
            pools.append(mem[perm[1:]])
        Q = np.asarray(queries)
        # centroid baseline on same queries/regions
        C = np.asarray([reg["centroid"] for reg in elig])
        Dc = distances(Q, C)
        order = np.argsort(Dc, axis=1)
        base_top1 = float(np.mean([order[i, 0] == i for i in range(len(Q))]))
        base_top5 = float(np.mean([i in order[i, :5] for i in range(len(Q))]))
        for strategy in ("random", "central", "diverse"):
            reps = [choose_reps(pool, r, strategy, rng, reg["centroid"])
                    for pool, reg in zip(pools, elig)]
            # score every query against every region's representative set: min distance
            scores = np.empty((len(Q), len(elig)), dtype=float)
            for j, rep in enumerate(reps):
                scores[:, j] = distances(Q, rep).min(1)
            ords = np.argsort(scores, axis=1)
            top1 = float(np.mean([ords[i, 0] == i for i in range(len(Q))]))
            top5 = float(np.mean([i in ords[i, :5] for i in range(len(Q))]))
            out["results"].append({
                "r_members": r, "strategy": strategy, "eligible_regions": len(elig),
                "query_members": len(Q), "top1": top1, "top5": top5,
                "centroid_baseline_top1": base_top1, "centroid_baseline_top5": base_top5,
                "approx_raw_bytes_all_regions": int(sum(r * 128 * 4 for _ in range(len(elig)))),
                "approx_bytes_per_region": r * 128 * 4,
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
