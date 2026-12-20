"""Stage I: member-cleanup order study (recency vs peak-protected tier)."""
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
    enforce_members_protected_tier, enforce_members_recency,
)
from tools.stage_i_capacity_forgetting import NOW, population  # noqa: E402

N = 200
MEMBERS_PER_REGION = 8
BUDGET_FRACTIONS = (0.75, 0.5, 0.25)


def build(seed, scenario):
    rng = np.random.default_rng(seed + 1000)
    r = random.Random(seed)
    ss = StateSpace(dim=8)
    ss._total_steps = NOW
    pop = population(seed, scenario, N)
    for i, p in enumerate(pop):
        a = Attractor(mu=np.full(8, 0.01 * i), amp=0.5, scale=1.0)
        a.uid = p["uid"]
        a._assigned = p["assigned"]
        a._born_step = p["born"]
        a._last_seen_step = NOW - int(p["dt"])
        a._peak_surprise = p["peak"]
        mems = [rng.normal(0.0, 0.1, size=8) for _ in range(MEMBERS_PER_REGION)]
        a.members = collections.deque(mems, maxlen=64)
        ss._attractors.append(a)
    return ss


def stats(ss, before_members):
    kept = {int(a.uid): len(a.members) for a in ss.attractors()}
    n = len(ss.attractors())
    peaks = np.asarray([float(getattr(a, "_peak_surprise", 0.0)) for a in ss.attractors()])
    high_idx = set(np.argsort(-peaks, kind="stable")[:max(1, n // 4)].tolist())
    high = [ss._attractors[i] for i in high_idx]
    return {
        "total_members": sum(kept.values()),
        "regions_with_any_member": sum(v > 0 for v in kept.values()),
        "high_n": len(high),
        "high_with_any_member": sum(len(a.members) > 0 for a in high),
        "high_with_2plus": sum(len(a.members) >= 2 for a in high),
        "high_members_total": sum(len(a.members) for a in high),
        "high_members_fraction": sum(len(a.members) for a in high) / max(1, len(high) * MEMBERS_PER_REGION),
        "all_members_initial": N * MEMBERS_PER_REGION,
    }


def main():
    out = []
    for scenario in ("orthogonal", "old_vivid", "recent_vivid"):
        for frac in BUDGET_FRACTIONS:
            for policy in ("recency", "protected25"):
                rows = []
                for seed in range(20):
                    ss = build(seed, scenario)
                    budget = int(N * MEMBERS_PER_REGION * frac)
                    if policy == "recency":
                        enforce_members_recency(ss, budget)
                    else:
                        enforce_members_protected_tier(ss, budget, 0.25, 2)
                    rows.append(stats(ss, N * MEMBERS_PER_REGION))
                means = {k: statistics.mean(r[k] for r in rows) for k in rows[0]}
                stds = {k: statistics.stdev(r[k] for r in rows) for k in rows[0]}
                row = {"scenario": scenario, "budget_fraction": frac, "policy": policy,
                       "seeds": 20, "budget_members": int(N * MEMBERS_PER_REGION * frac),
                       "means": means, "stds": stds}
                out.append(row)
                print(f"{scenario:13s} keep={frac:.2f} {policy:11s} "
                      f"totalMembers={means['total_members']:.0f} "
                      f"highAny={means['high_with_any_member']:.1f}/{means['high_n']:.0f} "
                      f"high2plus={means['high_with_2plus']:.1f} "
                      f"highMemsFrac={means['high_members_fraction']:.3f}", flush=True)
    path = ROOT / "data/experiments/stage_i_member_cleanup_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"n": N, "members_per_region": MEMBERS_PER_REGION,
                                "budget_fractions": BUDGET_FRACTIONS, "results": out},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
