"""Stage I: isolated end-to-end validation: fold -> compact notebook -> recall."""
from __future__ import annotations

import collections
import json
import pathlib
import random
import statistics
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    complete_region_record, fold_to_capacity_curve, fold_to_capacity_tiered,
    select_diverse_members,
)

N = 200
DIM = 128
SEED = 42
KEEP = 100


def build():
    rng = np.random.default_rng(SEED)
    r = random.Random(SEED)
    ss = StateSpace(dim=DIM)
    ss._total_steps = 10000
    recs = {}
    queries = {}
    high_uids = set()
    for i in range(N):
        mu = rng.normal(0.0, 20.0, size=DIM)
        a = Attractor(mu=mu, amp=0.5, scale=10.0)
        a.uid = i + 1
        a._assigned = r.randint(4, 40)
        a._born_step = 0
        high = i < N // 4
        if high:
            high_uids.add(a.uid)
            a._peak_surprise = float(r.uniform(5.0, 12.0))
            dt = r.randint(6000, 9800)
        else:
            a._peak_surprise = float(r.uniform(0.05, 0.3))
            dt = r.randint(500, 5000)
        a._last_seen_step = ss._total_steps - dt
        members = [mu + rng.normal(0.0, 0.05 * a.scale, size=DIM) for _ in range(6)]
        queries[a.uid] = members[0]
        pool = np.asarray(members[1:], dtype=float)
        compact_members = select_diverse_members(pool.tolist(), 2)
        rec = complete_region_record(a)
        rec["members"] = compact_members
        rec["member_count"] = len(compact_members)
        rec["member_sampling"] = "diverse_top2"
        recs[a.uid] = rec
        a.members = collections.deque(members, maxlen=64)
        ss._attractors.append(a)
    return ss, recs, queries, high_uids


def eval_recall(removed, recs, queries):
    R = sorted(removed)
    # score = min distance from query to that folded region's stored member reps
    top1 = top5 = 0
    cent_top1 = cent_top5 = 0
    for k, uid in enumerate(R):
        q = queries[uid]
        d = []
        dc = []
        for other in R:
            reps = np.asarray(recs[other]["members"], dtype=float)
            d.append(float(np.sqrt(((reps - q) ** 2).sum(1)).min()))
            mu = np.asarray(recs[other]["mu"], dtype=float)
            dc.append(float(np.sqrt(((mu - q) ** 2).sum())))
        order = np.argsort(d)
        top1 += int(order[0] == k)
        top5 += int(k in order[:5])
        ordc = np.argsort(dc)
        cent_top1 += int(ordc[0] == k)
        cent_top5 += int(k in ordc[:5])
    n = max(1, len(R))
    return {"n_folded": len(R), "member_recall_top1": top1 / n, "member_recall_top5": top5 / n,
            "centroid_recall_top1": cent_top1 / n, "centroid_recall_top5": cent_top5 / n}


def main():
    ss0, recs, queries, high_uids = build()
    before_uids = {a.uid for a in ss0.attractors()}
    out = {"n": N, "keep_target": KEEP, "policies": {}}
    for policy in ("recency", "curve", "tiered25"):
        ss, recs2, q2, high2 = build()
        measure = lambda: 1000 * len(ss.attractors())
        if policy == "recency":
            removed_n = ss.fold_to_capacity(measure, budget_bytes=1000 * KEEP)
        elif policy == "curve":
            removed_n = fold_to_capacity_curve(ss, measure, budget_bytes=1000 * KEEP)
        else:
            removed_n = fold_to_capacity_tiered(ss, measure, budget_bytes=1000 * KEEP,
                                                 protected_fraction=0.25)
        kept = {a.uid for a in ss.attractors()}
        removed = (before_uids - kept)
        rec = eval_recall(removed, recs2, q2)
        rec.update({
            "removed": removed_n, "n_after": len(kept),
            "high_surprise_folded": len(removed & high2),
            "high_surprise_folded_fraction": len(removed & high2) / max(1, len(high2)),
            "compact_json_bytes_for_folded": sum(len(json.dumps(recs2[u], ensure_ascii=False).encode("utf-8")) for u in removed),
            "all_folded_have_peak": sum("_peak_surprise" in recs2[u] for u in removed),
            "all_folded_have_reps": sum(len(recs2[u]["members"]) > 0 for u in removed),
        })
        out["policies"][policy] = rec
        print(f"\n=== {policy} ===")
        print(json.dumps(rec, ensure_ascii=False, indent=2), flush=True)
    path = ROOT / "data/experiments/stage_i_pipeline_validation_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
