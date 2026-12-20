"""Stage I: combined cleanup + fold shadow comparison on a temp live snapshot."""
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
    enforce_members_protected_floor, enforce_members_protected_tier, enforce_members_recency,
    fold_to_capacity_curve, fold_to_capacity_tiered,
)

OUT = ROOT / "data/experiments/stage_i_shadow_combined_results.json"


def load_payload():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    return pickle.loads(tmp.read_bytes())


def make_space(payload):
    ss = StateSpace(dim=128)
    ss._total_steps = int(payload.get("total_steps", 0))
    for a in payload["attractors"]:
        obj = Attractor(mu=np.asarray(a["mu"], dtype=float), amp=float(a.get("amp", 0.0)), scale=a.get("scale"))
        obj.uid = int(a.get("uid", 0))
        obj._assigned = int(a.get("_assigned", 0))
        obj._born_step = int(a.get("_born_step", 0))
        obj._last_seen_step = int(a.get("_last_seen_step", 0))
        obj._peak_surprise = float(a.get("_peak_surprise", 0.0))
        obj._decay_factor = a.get("_decay_factor")
        obj.members = collections.deque(a.get("members") or [], maxlen=64)
        ss._attractors.append(obj)
    return ss


def main():
    payload = load_payload()
    out = {"n_initial": len(payload["attractors"]), "rows": []}
    combos = [("current", 12000, "recency", "recency"),
              ("current_cleanup+curve", 12000, "recency", "curve"),
              ("current_cleanup+tiered25", 12000, "recency", "tiered25")]
    for budget in (9000, 6000):
        for cleanup in ("recency", "protected25", "protected_floor4"):
            for fold in ("recency", "curve", "tiered25"):
                combos.append((f"B{budget}_{cleanup}_{fold}", budget, cleanup, fold))
    for label, budget, cleanup, fold in combos:
        ss = make_space(payload)
        if cleanup == "recency":
            enforce_members_recency(ss, budget)
        elif cleanup == "protected25":
            enforce_members_protected_tier(ss, budget, 0.25, 2)
        else:
            enforce_members_protected_floor(ss, budget, 0.25, 4)
        members_after_cleanup = sum(len(a.members) for a in ss.attractors())
        members_after_fold = None
        peaks = np.asarray([a._peak_surprise for a in ss.attractors()])
        n0 = len(peaks)
        k10 = max(1, int(n0 * 0.10)); k25 = max(1, int(n0 * 0.25))
        high10 = {ss.attractors()[i].uid for i in np.argsort(-peaks, kind="stable")[:k10]}
        high25 = {ss.attractors()[i].uid for i in np.argsort(-peaks, kind="stable")[:k25]}
        target = n0 // 2
        measure = lambda: 1000 * len(ss.attractors())
        if fold == "recency":
            removed = ss.fold_to_capacity(measure, budget_bytes=1000 * target)
        elif fold == "curve":
            removed = fold_to_capacity_curve(ss, measure, budget_bytes=1000 * target)
        else:
            removed = fold_to_capacity_tiered(ss, measure, budget_bytes=1000 * target, protected_fraction=0.25)
        kept = {a.uid for a in ss.attractors()}
        kept_with_members = {a.uid for a in ss.attractors() if len(a.members) > 0}
        row = {
            "label": label, "member_budget": budget, "cleanup": cleanup, "fold": fold,
            "n_after_cleanup": n0, "n_after_fold": len(kept), "removed": removed,
            "members_after_cleanup": members_after_cleanup,
            "members_after_fold": sum(len(a.members) for a in ss.attractors()),
            "high10_n": len(high10), "high10_kept_body": len(high10 & kept),
            "high10_kept_with_members": len(high10 & kept_with_members),
            "high25_n": len(high25), "high25_kept_body": len(high25 & kept),
            "high25_kept_with_members": len(high25 & kept_with_members),
            "ordinary_with_members": len(kept_with_members - high25),
        }
        out["rows"].append(row)
        print(f"{label:28s} after={len(kept):4d} high10_body={row['high10_kept_body']:3d}/{len(high10)} "
              f"high10_mem={row['high10_kept_with_members']:2d} high25_body={row['high25_kept_body']:3d}/{len(high25)} "
              f"high25_mem={row['high25_kept_with_members']:2d}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
