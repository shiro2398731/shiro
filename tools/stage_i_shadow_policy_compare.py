"""Stage I shadow policy comparison on a temp copy of the real live snapshot."""
from __future__ import annotations

import collections
import json
import pathlib
import pickle
import shutil
import statistics
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    enforce_members_protected_tier, enforce_members_recency,
    fold_to_capacity_curve, fold_to_capacity_tiered,
)

OUT = ROOT / "data/experiments/stage_i_shadow_policy_compare_results.json"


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


def high_indices(space, frac=0.10):
    peaks = np.asarray([float(a._peak_surprise) for a in space.attractors()])
    k = max(1, int(len(peaks) * frac))
    return set(np.argsort(-peaks, kind="stable")[:k].tolist())


def member_stats(space):
    high = high_indices(space, 0.10)
    members = [len(a.members) for a in space.attractors()]
    return {"total_members": int(sum(members)),
            "regions_with_any_member": int(sum(m > 0 for m in members)),
            "high_n": len(high),
            "high_with_any_member": int(sum(members[i] > 0 for i in high)),
            "high_with_2plus": int(sum(members[i] >= 2 for i in high)),
            "high_members_total": int(sum(members[i] for i in high))}


def main():
    payload = load_payload()
    out = {"initial": member_stats(make_space(payload)), "member_cleanup": [], "capacity_fold": []}
    # 1) member cleanup at several budgets
    for budget in (12000, 8000, 6000, 4000):
        for policy in ("recency", "protected25"):
            ss = make_space(payload)
            if policy == "recency":
                removed = enforce_members_recency(ss, budget)
            else:
                removed = enforce_members_protected_tier(ss, budget, 0.25, 2)
            st = member_stats(ss)
            st.update({"budget": budget, "policy": policy, "removed_members": removed})
            out["member_cleanup"].append(st)
            print(f"cleanup B={budget} {policy:11s} members={st['total_members']} "
                  f"regions_with_members={st['regions_with_any_member']} "
                  f"high_with_member={st['high_with_any_member']}/{st['high_n']} "
                  f"high_2plus={st['high_with_2plus']} high_members={st['high_members_total']}",
                  flush=True)
    # 2) capacity fold at keep ~50% of regions, after current-regime cleanup at 12000
    n = len(payload["attractors"])
    keep_target = n // 2
    for policy in ("recency", "curve", "tiered25"):
        ss = make_space(payload)
        enforce_members_recency(ss, 12000)
        before_high = high_indices(ss, 0.10)
        before_uids = {a.uid: i for i, a in enumerate(ss.attractors())}
        measure = lambda: 1000 * len(ss.attractors())
        if policy == "recency":
            removed = ss.fold_to_capacity(measure, budget_bytes=1000 * keep_target)
        elif policy == "curve":
            removed = fold_to_capacity_curve(ss, measure, budget_bytes=1000 * keep_target)
        else:
            removed = fold_to_capacity_tiered(ss, measure, budget_bytes=1000 * keep_target,
                                               protected_fraction=0.25)
        kept_uids = {a.uid for a in ss.attractors()}
        removed_uids = set(before_uids) - kept_uids
        high_uids = {ss.attractors()[i].uid for i in range(n)} if False else None
        # high set in original uids via snapshot positions before folding
        ss0 = make_space(payload)
        enforce_members_recency(ss0, 12000)
        high_uids = {ss0.attractors()[i].uid for i in high_indices(ss0, 0.10)}
        row = {"policy": policy, "keep_target": keep_target, "n_after": len(kept_uids),
               "removed": removed, "high_peak_n": len(high_uids),
               "high_surprise_folded": len(removed_uids & high_uids),
               "high_surprise_folded_without_members": sum(
                   1 for a in ss0.attractors() if a.uid in (removed_uids & high_uids) and not len(a.members)),
               "high_surprise_folded_without_members_note": "pre-fold remaining-member check"}
        out["capacity_fold"].append(row)
        print(f"fold {policy:8s} after={len(kept_uids)} removed={removed} "
              f"high_folded={row['high_surprise_folded']}/{row['high_peak_n']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out["initial"], ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
