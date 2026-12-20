"""Stage I: complete-record notebook + member-cue recall in an isolated sandbox."""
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
    complete_region_record, fold_to_capacity_curve,
)

N = 200
DIM = 128
NOW = 10000
SEED = 42
KEEP = 100


def make_space():
    rng = np.random.default_rng(SEED)
    r = random.Random(SEED)
    ss = StateSpace(dim=DIM)
    ss._total_steps = NOW
    for i in range(N):
        mu = rng.normal(0.0, 20.0, size=DIM)
        scale = 10.0
        a = Attractor(mu=mu, amp=0.5, scale=scale)
        a.uid = i + 1
        a._assigned = r.randint(4, 40)
        a._born_step = 0
        a._last_seen_step = NOW - r.randint(100, 9000)
        a._peak_surprise = r.uniform(5.0, 12.0) if i % 4 == 0 else r.uniform(0.05, 0.3)
        members = []
        for _ in range(4):
            members.append((mu + rng.normal(0.0, 0.05 * scale, size=DIM)).astype(np.float32))
        a.members = collections.deque(members, maxlen=64)
        ss._attractors.append(a)
    return ss


def main():
    ss = make_space()
    before = {int(a.uid): complete_region_record(a) for a in ss._attractors}
    removed = fold_to_capacity_curve(ss, lambda: 1000 * len(ss.attractors()), budget_bytes=1000 * KEEP)
    kept_uids = {int(a.uid) for a in ss.attractors()}
    removed_records = [before[u] for u in before if u not in kept_uids]
    assert len(removed_records) >= 1 and len(kept_uids) >= 1
    mu = np.asarray([r["mu"] for r in removed_records], dtype=float)
    peaks = np.asarray([r["_peak_surprise"] for r in removed_records], dtype=float)
    scale = float(np.median([r["scale"] for r in removed_records]))
    rng = np.random.default_rng(SEED + 1)

    recall = []
    for alpha in (0.0, 0.02, 0.05, 0.1, 0.2):
        top1 = top5 = 0
        for i, rec in enumerate(removed_records):
            cue = np.asarray(rec["members"][0], dtype=float)
            if alpha:
                cue = cue + rng.normal(0.0, alpha * scale, size=DIM)
            dd = ((mu - cue) ** 2).sum(1)
            order = np.argsort(dd)[:5]
            top1 += int(order[0] == i)
            top5 += int(i in order)
        recall.append({"extra_noise_alpha_scale": alpha, "top1": top1 / len(removed_records),
                       "top5": top5 / len(removed_records), "n": len(removed_records)})
    # storage billing: full record vs old-style centroid-only summary (no members/no peak)
    full_bytes = sum(len(json.dumps(r, ensure_ascii=False).encode("utf-8")) for r in removed_records)
    stripped = []
    for r in removed_records:
        s = dict(r)
        s["members"] = None
        s.pop("_peak_surprise", None)
        s["member_count"] = 0
        stripped.append(s)
    stripped_bytes = sum(len(json.dumps(r, ensure_ascii=False).encode("utf-8")) for r in stripped)
    out = {
        "dim": DIM, "n_regions": N, "kept": len(kept_uids), "removed": len(removed_records),
        "median_scale": scale,
        "member_cue_recall": recall,
        "bytes_full_records": full_bytes,
        "bytes_stripped_summary_records": stripped_bytes,
        "bytes_per_full_record": full_bytes / len(removed_records),
        "bytes_per_stripped_record": stripped_bytes / len(removed_records),
        "full_over_stripped": full_bytes / max(1, stripped_bytes),
        "peak_present_in_full": sum("_peak_surprise" in r for r in removed_records),
        "members_nonempty_in_full": sum(bool(r["members"]) for r in removed_records),
    }
    path = ROOT / "data/experiments/stage_i_complete_notebook_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", path)


if __name__ == "__main__":
    main()
