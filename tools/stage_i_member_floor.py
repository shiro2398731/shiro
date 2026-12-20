"""Stage I: balanced member cleanup candidate (protected floor 2 vs tier/all)."""
from __future__ import annotations

import collections
import json
import pathlib
import pickle
import random
import shutil
import statistics
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    enforce_members_protected_floor, enforce_members_protected_tier, enforce_members_recency,
)
from tools.stage_i_capacity_forgetting import NOW, population  # noqa: E402

OUT = ROOT / "data/experiments/stage_i_member_floor_results.json"


def synthetic_stats(ss):
    attrs = ss.attractors(); n = len(attrs)
    peaks = np.asarray([a._peak_surprise for a in attrs])
    k = max(1, int(round(n * 0.25)))
    high = set(np.argsort(-peaks, kind="stable")[:k].tolist())
    mems = [len(a.members) for a in attrs]
    return {"total_members": int(sum(mems)),
            "high_with_any": int(sum(mems[i] > 0 for i in high)),
            "high_with_2plus": int(sum(mems[i] >= 2 for i in high)),
            "high_members": int(sum(mems[i] for i in high)),
            "ordinary_with_any": int(sum(mems[i] > 0 for i in range(n) if i not in high)),
            "ordinary_regions": n - len(high)}


def real_stats(ss):
    attrs = ss.attractors(); n = len(attrs)
    peaks = np.asarray([a._peak_surprise for a in attrs])
    k = max(1, int(round(n * 0.10)))
    high = set(np.argsort(-peaks, kind="stable")[:k].tolist())
    mems = [len(a.members) for a in attrs]
    return {"total_members": int(sum(mems)),
            "high_with_any": int(sum(mems[i] > 0 for i in high)),
            "high_with_2plus": int(sum(mems[i] >= 2 for i in high)),
            "high_members": int(sum(mems[i] for i in high)),
            "ordinary_with_any": int(sum(mems[i] > 0 for i in range(n) if i not in high)),
            "all_with_any": int(sum(m > 0 for m in mems))}


def synth_space(seed, scenario, members=8, dim=8):
    rng = np.random.default_rng(seed + 500)
    ss = StateSpace(dim=dim); ss._total_steps = NOW
    for i, p in enumerate(population(seed, scenario, 200)):
        a = Attractor(mu=np.full(dim, 0.01 * i), amp=0.5, scale=1.0)
        a.uid = p["uid"]; a._assigned = p["assigned"]; a._born_step = p["born"]
        a._last_seen_step = NOW - int(p["dt"]); a._peak_surprise = p["peak"]
        a.members = collections.deque([rng.normal(0, 0.1, size=dim) for _ in range(members)], maxlen=64)
        ss._attractors.append(a)
    return ss


def real_space(payload):
    ss = StateSpace(dim=128); ss._total_steps = int(payload.get("total_steps", 0))
    for a in payload["attractors"]:
        obj = Attractor(mu=np.asarray(a["mu"], float), amp=float(a.get("amp", 0.0)), scale=a.get("scale"))
        obj.uid = int(a.get("uid", 0)); obj._assigned = int(a.get("_assigned", 0))
        obj._born_step = int(a.get("_born_step", 0)); obj._last_seen_step = int(a.get("_last_seen_step", 0))
        obj._peak_surprise = float(a.get("_peak_surprise", 0.0)); obj._decay_factor = a.get("_decay_factor")
        obj.members = collections.deque(a.get("members") or [], maxlen=64)
        ss._attractors.append(obj)
    return ss


def apply_cleanup(ss, policy, budget):
    if policy == "recency":
        return enforce_members_recency(ss, budget)
    if policy == "protected25":
        return enforce_members_protected_tier(ss, budget, 0.25, 2)
    if policy == "protected_floor2":
        return enforce_members_protected_floor(ss, budget, 0.25, 2)
    if policy == "protected_floor4":
        return enforce_members_protected_floor(ss, budget, 0.25, 4)
    raise ValueError(policy)


def main():
    out = {"synthetic": [], "real_snapshot": []}
    # synthetic: 200 regions * 8 members; budgets 75/50/25%; top25% high
    for scenario in ("old_vivid", "orthogonal", "recent_vivid"):
        for frac in (0.75, 0.50, 0.25):
            for policy in ("recency", "protected25", "protected_floor2", "protected_floor4"):
                rows = []
                for seed in range(20):
                    ss = synth_space(seed, scenario)
                    apply_cleanup(ss, policy, int(200 * 8 * frac))
                    rows.append(synthetic_stats(ss))
                means = {k: statistics.mean(r[k] for r in rows) for k in rows[0]}
                row = {"scenario": scenario, "budget_fraction": frac, "policy": policy,
                       "budget_members": int(200 * 8 * frac), "seeds": 20, "means": means}
                out["synthetic"].append(row)
                print(f"syn {scenario:13s} keep={frac:.2f} {policy:16s} "
                      f"highAny={means['high_with_any']:.1f}/50 highMems={means['high_members']:.0f} "
                      f"ordinaryWithAny={means['ordinary_with_any']:.1f}/150 total={means['total_members']:.0f}", flush=True)
    # real snapshot: budgets 8000/6000/4000; top10% high
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    for budget in (8000, 6000, 4000):
        for policy in ("recency", "protected25", "protected_floor2", "protected_floor4"):
            ss = real_space(payload)
            apply_cleanup(ss, policy, budget)
            st = real_stats(ss)
            row = {"budget_members": budget, "policy": policy, "stats": st}
            out["real_snapshot"].append(row)
            print(f"real B={budget} {policy:16s} highAny={st['high_with_any']}/218 "
                  f"high2plus={st['high_with_2plus']} highMems={st['high_members']} "
                  f"allWithAny={st['all_with_any']} ordinaryWithAny={st['ordinary_with_any']} total={st['total_members']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
