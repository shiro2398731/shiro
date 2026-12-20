"""Stage I: isolated full pipeline cleanup -> fold -> compact notebook -> recall."""
from __future__ import annotations

import collections
import json
import pathlib
import random
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    compact_region_record, enforce_members_protected_tier, enforce_members_recency,
    select_diverse_members,
)

N = 200
DIM = 128
SEED = 42
KEEP_REGIONS = 100
MEMBER_BUDGET_FRAC = 0.5


def build():
    rng = np.random.default_rng(SEED)
    r = random.Random(SEED)
    ss = StateSpace(dim=DIM)
    ss._total_steps = 10000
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
        members = [mu + rng.normal(0.0, 0.05 * a.scale, size=DIM) for _ in range(8)]
        queries[a.uid] = members[0]
        a.members = collections.deque(members[1:], maxlen=64)  # 7 stored, 1 held out
        ss._attractors.append(a)
    return ss, queries, high_uids


def main():
    out = {}
    for cleanup in ("recency", "protected25"):
        ss, queries, high_uids = build()
        initial_members = sum(len(a.members) for a in ss.attractors())
        budget_members = int(initial_members * MEMBER_BUDGET_FRAC)
        if cleanup == "recency":
            enforce_members_recency(ss, budget_members)
        else:
            enforce_members_protected_tier(ss, budget_members, 0.25, 2)
        members_after_cleanup = sum(len(a.members) for a in ss.attractors())
        # capture compact candidate records of regions that will be folded
        before = {int(a.uid): a for a in ss.attractors()}
        recs_before = {u: compact_region_record(a, max_members=2) for u, a in before.items()}
        measure = lambda: 1000 * len(ss.attractors())
        # deliberate recency folding: high-surprise old regions will be folded,
        # so cleanup policy's effect on whether their cues survive is exposed
        removed_n = ss.fold_to_capacity(measure, budget_bytes=1000 * KEEP_REGIONS)
        kept = {int(a.uid) for a in ss.attractors()}
        removed = set(before) - kept
        R = sorted(removed)
        Rset = set(R)
        # records exist as captured before fold; reps from members remaining after cleanup
        records = {u: recs_before[u] for u in R}
        queries2 = queries
        # recall: score each query against folded records. If record has reps use
        # min distance to reps; else fallback to centroid.
        top1_hy = top5_hy = top1_cent = top5_cent = 0
        n_with_reps = 0
        for k, u in enumerate(R):
            q = queries2[u]
            d_hy = []; d_cent = []
            for v in R:
                rec = records[v]
                reps = np.asarray(rec["members"], dtype=float) if rec["members"] else None
                if reps is not None and len(reps):
                    d_hy.append(float(np.sqrt(((reps - q) ** 2).sum(1)).min()))
                else:
                    mu = np.asarray(rec["mu"], dtype=float)
                    d_hy.append(float(np.sqrt(((mu - q) ** 2).sum())))
                mu = np.asarray(rec["mu"], dtype=float)
                d_cent.append(float(np.sqrt(((mu - q) ** 2).sum())))
            order = np.argsort(d_hy)
            top1_hy += int(order[0] == k); top5_hy += int(k in order[:5])
            orderc = np.argsort(d_cent)
            top1_cent += int(orderc[0] == k); top5_cent += int(k in orderc[:5])
            if records[u]["members"]:
                n_with_reps += 1
        out[cleanup] = {
            "initial_members": initial_members, "member_budget": budget_members,
            "members_after_cleanup": members_after_cleanup,
            "n_folded": len(R), "n_after": len(kept),
            "folded_with_reps": sum(bool(records[u]["members"]) for u in R),
            "high_surprise_folded": len(Rset & high_uids),
            "high_surprise_folded_with_reps": sum(bool(records[u]["members"]) for u in (Rset & high_uids)),
            "hybrid_recall_top1": top1_hy / max(1, len(R)),
            "hybrid_recall_top5": top5_hy / max(1, len(R)),
            "centroid_recall_top1": top1_cent / max(1, len(R)),
            "centroid_recall_top5": top5_cent / max(1, len(R)),
            "records_with_reps_for_eval": n_with_reps,
        }
        print("\n===", cleanup, "===")
        print(json.dumps(out[cleanup], ensure_ascii=False, indent=2), flush=True)
    path = ROOT / "data/experiments/stage_i_full_pipeline_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
