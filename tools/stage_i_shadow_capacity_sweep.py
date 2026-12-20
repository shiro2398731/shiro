"""Stage I: real-snapshot shadow capacity sweep (read-only temp l5)."""
from __future__ import annotations

import collections
import json
import pathlib
import pickle
import shutil
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    enforce_members_recency, fold_to_capacity_curve, fold_to_capacity_tiered,
)

OUT = ROOT / "data/experiments/stage_i_shadow_capacity_sweep_results.json"


def load_payload():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    return pickle.loads(tmp.read_bytes())


def make_space(payload):
    ss = StateSpace(dim=128)
    ss._total_steps = int(payload.get("total_steps", 0))
    for a in payload["attractors"]:
        obj = Attractor(mu=np.asarray(a["mu"], dtype=float), amp=float(a.get("amp", 0.0)),
                        scale=a.get("scale"))
        obj.uid = int(a.get("uid", 0))
        obj._assigned = int(a.get("_assigned", 0))
        obj._born_step = int(a.get("_born_step", 0))
        obj._last_seen_step = int(a.get("_last_seen_step", 0))
        obj._peak_surprise = float(a.get("_peak_surprise", 0.0))
        obj._decay_factor = a.get("_decay_factor")
        obj.members = collections.deque(a.get("members") or [], maxlen=64)
        ss._attractors.append(obj)
    return ss


def high_uids_by_rank(ss, frac):
    attrs = ss.attractors()
    peaks = np.asarray([float(a._peak_surprise) for a in attrs])
    k = max(1, int(len(attrs) * frac))
    idx = np.argsort(-peaks, kind="stable")[:k]
    return {attrs[i].uid for i in idx}


def main():
    payload = load_payload()
    n0 = len(payload["attractors"])
    out = {"n_initial": n0, "keep_fractions": [0.25, 0.5, 0.75], "results": []}
    for frac in (0.25, 0.5, 0.75):
        target = int(round(n0 * frac))
        for policy in ("recency", "curve", "tiered10", "tiered25"):
            ss = make_space(payload)
            enforce_members_recency(ss, 12000)  # current-regime cleanup (only 1 member)
            high10 = high_uids_by_rank(ss, 0.10)
            high25 = high_uids_by_rank(ss, 0.25)
            kept_before = {a.uid for a in ss.attractors()}
            measure = lambda: 1000 * len(ss.attractors())
            if policy == "recency":
                removed = ss.fold_to_capacity(measure, budget_bytes=1000 * target)
            elif policy == "curve":
                removed = fold_to_capacity_curve(ss, measure, budget_bytes=1000 * target)
            elif policy == "tiered10":
                removed = fold_to_capacity_tiered(ss, measure, budget_bytes=1000 * target, protected_fraction=0.10)
            else:
                removed = fold_to_capacity_tiered(ss, measure, budget_bytes=1000 * target, protected_fraction=0.25)
            kept = {a.uid for a in ss.attractors()}
            removed_uids = kept_before - kept
            row = {
                "keep_target_fraction": frac, "keep_target_regions": target, "policy": policy,
                "n_after": len(kept), "removed": removed,
                "high10_n": len(high10), "high10_removed": len(high10 & removed_uids),
                "high10_retention": len(high10 & kept) / max(1, len(high10)),
                "high25_n": len(high25), "high25_removed": len(high25 & removed_uids),
                "high25_retention": len(high25 & kept) / max(1, len(high25)),
            }
            out["results"].append(row)
            print(f"keep={frac:.2f} target={target} {policy:8s} after={row['n_after']} "
                  f"high10_removed={row['high10_removed']}/{row['high10_n']} "
                  f"high25_removed={row['high25_removed']}/{row['high25_n']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
