"""Stage I research: capacity forgetting policies for her living state space.

Read-only / isolated experiments. No live P2 state and no terrain.py behavior is
changed; candidates operate on temporary StateSpace copies from tests/tools.
"""
from __future__ import annotations

from typing import Any
import collections

import numpy as np

from .terrain import FOLD_BATCH_DIVISOR, MIN_ASSIGN_FOR_INTERVAL


def complete_region_record(attractor: Any) -> dict[str, Any]:
    """Research-only full notebook record: unlike the live ExternalMemory.append
    today, keep peak surprise and all member states (deque -> list of lists)."""
    def _get(name: str, default=None):
        if isinstance(attractor, dict):
            return attractor.get(name, default)
        return getattr(attractor, name, default)

    def _scalar(name: str, default=None):
        v = _get(name, default)
        if v is None:
            return None
        if isinstance(v, (int,)) and name in ("uid", "_assigned", "_born_step", "_last_seen_step"):
            return int(v)
        try:
            return float(v)
        except (TypeError, ValueError):
            return v

    members = _get("members", None)
    if members is None:
        mem_list: list[list[float]] = []
    else:
        mem_list = [np.asarray(m, dtype=float).tolist() for m in members]
    mu = _get("mu", None)
    return {
        "uid": int(_get("uid", 0)),
        "_assigned": int(_get("_assigned", 0)),
        "amp": float(_get("amp", 0.0)),
        "_born_step": int(_get("_born_step", 0)),
        "_last_seen_step": int(_get("_last_seen_step", 0)),
        "_decay_factor": _scalar("_decay_factor"),
        "born_t": _get("born_t", None),
        "_peak_surprise": float(_get("_peak_surprise", 0.0)),
        "mu": np.asarray(mu, dtype=float).tolist() if mu is not None else None,
        "scale": _scalar("scale"),
        "members": mem_list,
        "member_count": len(mem_list),
    }


def select_diverse_members(members: list[Any], max_members: int = 4) -> list[list[float]]:
    """Choose <=max_members representatives: medoid, then farthest-point sampling.
    Deterministic; ties broken by original index. Pure list[list[float]] output."""
    mats = [np.asarray(m, dtype=float).ravel() for m in members]
    if not mats or max_members <= 0:
        return []
    arr = np.asarray(mats, dtype=float)
    n = len(arr)
    r = min(int(max_members), n)
    # pairwise Euclidean distances
    d = np.sqrt(((arr[:, None, :] - arr[None, :, :]) ** 2).sum(2))
    chosen = [int(np.argmin(d.sum(1)))]
    while len(chosen) < r:
        cand = [i for i in range(n) if i not in chosen]
        far = max(cand, key=lambda i: (min(float(d[i, c]) for c in chosen), -i))
        chosen.append(far)
    return [arr[i].tolist() for i in chosen]


def compact_region_record(attractor: Any, max_members: int = 4) -> dict[str, Any]:
    """Research candidate for live notebook: peak + summary + at most max_members
    diverse representative members (not all deque members)."""
    rec = complete_region_record(attractor)
    rec["members"] = select_diverse_members(rec.get("members") or [], max_members)
    rec["member_count"] = len(rec["members"])
    rec["member_sampling"] = f"diverse_top{int(max_members)}"
    return rec


def forgetting_scores(space: Any, now: int | None = None) -> list[float]:
    """Same per-region forgetting-curve score used by fold_auto:
    dt / tau, tau = tau_base * (1 + peak_surprise / typical_surprise).
    Higher score = more ready to forget.
    """
    now = int(space._total_steps if now is None else now)
    est: list[float] = []
    for a in space._attractors:
        n = int(getattr(a, "_assigned", 0))
        if n < MIN_ASSIGN_FOR_INTERVAL:
            continue
        life = max(now - int(getattr(a, "_born_step", 0)), 1)
        est.append(life / float(n))
    tau_base = float(np.median(est)) if est else 1.0
    tau_base = max(tau_base, float(np.finfo(float).eps))
    peaks = [float(getattr(a, "_peak_surprise", 0.0)) for a in space._attractors]
    if peaks:
        peak_med = float(np.median(peaks))
        if peak_med <= float(np.finfo(float).eps):
            mean_p = float(np.mean(peaks))
            peak_med = mean_p if mean_p > float(np.finfo(float).eps) else 1.0
    else:
        peak_med = 1.0
    scores = []
    for a in space._attractors:
        dt = now - int(getattr(a, "_last_seen_step", 0))
        tau = tau_base * (1.0 + float(getattr(a, "_peak_surprise", 0.0)) / peak_med)
        scores.append(float(dt) / max(float(tau), float(np.finfo(float).eps)))
    return scores


def fold_to_capacity_curve(space: Any, measure, budget_bytes: int) -> int:
    """Candidate capacity fold: select by forgetting-curve score instead of
    raw recency. Same batching / minimum-one-region / external-memory rules as
    StateSpace.fold_to_capacity; only used on isolated spaces in this study."""
    removed = 0
    while len(space._attractors) > 1 and float(measure()) > float(budget_bytes):
        batch = max(1, len(space._attractors) // FOLD_BATCH_DIVISOR)
        scores = forgetting_scores(space)
        ids = sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:batch]
        removed += space.apply_fold(ids)
        if space.journal is not None:
            space.journal.append_fold(ids)
    return removed


def fold_to_capacity_tiered(space: Any, measure, budget_bytes: int,
                            protected_fraction: float = 0.10) -> int:
    """Candidate capacity fold with a hard protected tier: the top
    protected_fraction of regions by peak surprise are folded only if budget
    cannot fit them (then falling back to forgetting_curve order inside the
    protected tier). Same capacity/minimum-one/batching/external-memory rules.
    """
    if not (0.0 <= protected_fraction <= 1.0):
        raise ValueError("protected_fraction must be in [0,1]")
    protected_uids = set()
    if space._attractors and protected_fraction > 0:
        k = max(1, int(round(len(space._attractors) * protected_fraction)))
        ranked = sorted(space._attractors,
                        key=lambda a: (-float(getattr(a, "_peak_surprise", 0.0)),
                                       int(getattr(a, "uid", 0))))
        protected_uids = {int(getattr(a, "uid", 0)) for a in ranked[:k]}
    removed = 0
    while len(space._attractors) > 1 and float(measure()) > float(budget_bytes):
        batch = max(1, len(space._attractors) // FOLD_BATCH_DIVISOR)
        scores = forgetting_scores(space)
        # Prefer folding unprotected regions; fall back to protected only when
        # no unprotected region remains.
        cand = [i for i, a in enumerate(space._attractors)
                if int(getattr(a, "uid", 0)) not in protected_uids]
        if not cand:
            cand = list(range(len(space._attractors)))
        ids = sorted(cand, key=lambda i: (-scores[i], i))[:batch]
        removed += space.apply_fold(ids)
        if space.journal is not None:
            space.journal.append_fold(ids)
    return removed


def fold_to_capacity_tiered_score(space: Any, measure, budget_bytes: int,
                                  protected_fraction: float = 0.25,
                                  score_fn: Callable[[Any], float] | None = None) -> int:
    """Candidate tiered fold where the protected tier is chosen by an arbitrary
    importance score_fn instead of current peak alone (e.g. cumulative
    importance = peak * log1p(assigned) or peak * assigned, or age-weighted).
    Same capacity/minimum-one/batching/external-memory rules.
    """
    if not (0.0 <= protected_fraction <= 1.0):
        raise ValueError("protected_fraction must be in [0,1]")
    if score_fn is None:
        score_fn = lambda a: float(getattr(a, "_peak_surprise", 0.0))
    n = len(space._attractors)
    protected_uids = set()
    if n and protected_fraction > 0:
        k = max(1, int(round(n * protected_fraction)))
        ranked = sorted(space._attractors,
                        key=lambda a: (-float(score_fn(a)), int(getattr(a, "uid", 0))))
        protected_uids = {int(getattr(a, "uid", 0)) for a in ranked[:k]}
    removed = 0
    while len(space._attractors) > 1 and float(measure()) > float(budget_bytes):
        batch = max(1, len(space._attractors) // FOLD_BATCH_DIVISOR)
        scores = forgetting_scores(space)
        cand = [i for i, a in enumerate(space._attractors)
                if int(getattr(a, "uid", 0)) not in protected_uids]
        if not cand:
            cand = list(range(len(space._attractors)))
        ids = sorted(cand, key=lambda i: (-scores[i], i))[:batch]
        removed += space.apply_fold(ids)
        if space.journal is not None:
            space.journal.append_fold(ids)
    return removed


def fold_to_capacity_tiered_quota(space: Any, measure, budget_bytes: int,
                                  protected_fraction: float = 0.25,
                                  quotas: list[tuple[float, Callable[[Any], float]]] | None = None
                                  ) -> int:
    """Hybrid tiered fold: split protected-tier seats among quota groups (share,
    score_fn), then fill any remaining seats by current peak. Default quotas:
    half historical cumulative importance, half current peak."""
    if not (0.0 <= protected_fraction <= 1.0):
        raise ValueError("protected_fraction must be in [0,1]")
    peak_fn = lambda a: float(getattr(a, "_peak_surprise", 0.0))
    hist_fn = lambda a: float(getattr(a, "_peak_surprise", 0.0)) * max(1, int(getattr(a, "_assigned", 0)))
    if quotas is None:
        quotas = [(0.5, hist_fn), (0.5, peak_fn)]
    n = len(space._attractors)
    protected_uids: set[int] = set()
    if n and protected_fraction > 0:
        k = max(1, int(round(n * protected_fraction)))
        for share, fn in quotas:
            kk = max(0, int(round(k * float(share))))
            ranked = sorted(space._attractors,
                            key=lambda a: (-float(fn(a)), int(getattr(a, "uid", 0))))
            for a in ranked:
                if len(protected_uids) >= k or kk <= 0:
                    break
                uid = int(getattr(a, "uid", 0))
                if uid not in protected_uids:
                    protected_uids.add(uid); kk -= 1
        # fill remaining seats by current peak
        if len(protected_uids) < k:
            for a in sorted(space._attractors, key=lambda a: (-peak_fn(a), int(getattr(a, "uid", 0)))):
                if len(protected_uids) >= k:
                    break
                protected_uids.add(int(getattr(a, "uid", 0)))
    removed = 0
    while len(space._attractors) > 1 and float(measure()) > float(budget_bytes):
        batch = max(1, len(space._attractors) // FOLD_BATCH_DIVISOR)
        scores = forgetting_scores(space)
        cand = [i for i, a in enumerate(space._attractors)
                if int(getattr(a, "uid", 0)) not in protected_uids]
        if not cand:
            cand = list(range(len(space._attractors)))
        ids = sorted(cand, key=lambda i: (-scores[i], i))[:batch]
        removed += space.apply_fold(ids)
        if space.journal is not None:
            space.journal.append_fold(ids)
    return removed


def enforce_members_recency(space: Any, max_total_members: int) -> int:
    """Research mirror of current StateSpace._enforce_total_members:
    clear members from least-recently-seen regions (can empty them)."""
    total = sum(len(a.members) for a in space._attractors)
    if total <= int(max_total_members):
        return 0
    excess = total - int(max_total_members)
    removed = 0
    for a in sorted(space._attractors, key=lambda a: int(getattr(a, "_last_seen_step", 0))):
        if excess <= 0:
            break
        drop = min(len(a.members), excess)
        for _ in range(drop):
            try:
                a.members.popleft()
            except Exception:  # noqa: BLE001
                break
        excess -= drop; removed += drop
        a._sigma_cache = None
    return removed


def enforce_members_protected_tier(space: Any, max_total_members: int,
                                   protected_fraction: float = 0.25,
                                   protected_floor: int = 2) -> int:
    """Research candidate: clear unprotected regions first (oldest-first);
    keep at least protected_floor members in top-peak protected regions while
    possible; if still over budget, trim protected from lowest peak upward
    (and finally below the floor) until it fits."""
    total = sum(len(a.members) for a in space._attractors)
    if total <= int(max_total_members):
        return 0
    excess = total - int(max_total_members)
    n = len(space._attractors)
    k = max(1, int(round(n * protected_fraction))) if n and protected_fraction > 0 else 0
    ranked = sorted(space._attractors,
                    key=lambda a: (-float(getattr(a, "_peak_surprise", 0.0)),
                                   int(getattr(a, "uid", 0))))
    protected = {int(getattr(a, "uid", 0)) for a in ranked[:k]}
    removed = 0
    # 1) unprotected, oldest first, may empty
    for a in sorted((a for a in space._attractors if int(getattr(a, "uid", 0)) not in protected),
                    key=lambda a: int(getattr(a, "_last_seen_step", 0))):
        if excess <= 0:
            break
        drop = min(len(a.members), excess)
        for _ in range(drop):
            a.members.popleft()
        excess -= drop; removed += drop
        if drop:
            a._sigma_cache = None
    # 2) protected: trim low-peak first down to the floor
    if excess > 0:
        for a in reversed(ranked[:k]):  # lowest peak first
            if excess <= 0:
                break
            room = max(0, len(a.members) - int(protected_floor))
            drop = min(room, excess)
            for _ in range(drop):
                a.members.popleft()
            excess -= drop; removed += drop
            if drop:
                a._sigma_cache = None
    # 3) still over: trim any remaining members, lowest peak first
    if excess > 0:
        for a in reversed(ranked[:k]):
            if excess <= 0:
                break
            drop = min(len(a.members), excess)
            for _ in range(drop):
                a.members.popleft()
            excess -= drop; removed += drop
            if drop:
                a._sigma_cache = None
    return removed


def enforce_members_protected_floor(space: Any, max_total_members: int,
                                    protected_fraction: float = 0.25,
                                    protected_floor: int = 2) -> int:
    """Balanced candidate: guarantee protected_floor members for top-peak
    protected regions, but trim their *extra* members first so ordinary regions
    can keep as many members as the remaining budget allows."""
    total = sum(len(a.members) for a in space._attractors)
    if total <= int(max_total_members):
        return 0
    excess = total - int(max_total_members)
    n = len(space._attractors)
    k = max(1, int(round(n * protected_fraction))) if n and protected_fraction > 0 else 0
    ranked = sorted(space._attractors,
                    key=lambda a: (-float(getattr(a, "_peak_surprise", 0.0)),
                                   int(getattr(a, "uid", 0))))
    protected = {int(getattr(a, "uid", 0)) for a in ranked[:k]}
    removed = 0
    # 1) protected extras above floor: lowest peak first
    for a in reversed(ranked[:k]):
        if excess <= 0:
            break
        room = max(0, len(a.members) - int(protected_floor))
        drop = min(room, excess)
        for _ in range(drop):
            a.members.popleft()
        excess -= drop; removed += drop
        if drop:
            a._sigma_cache = None
    # 2) unprotected oldest first, may empty
    for a in sorted((a for a in space._attractors if int(getattr(a, "uid", 0)) not in protected),
                    key=lambda a: int(getattr(a, "_last_seen_step", 0))):
        if excess <= 0:
            break
        drop = min(len(a.members), excess)
        for _ in range(drop):
            a.members.popleft()
        excess -= drop; removed += drop
        if drop:
            a._sigma_cache = None
    # 3) still over: protected below floor, lowest peak first
    if excess > 0:
        for a in reversed(ranked[:k]):
            if excess <= 0:
                break
            drop = min(len(a.members), excess)
            for _ in range(drop):
                a.members.popleft()
            excess -= drop; removed += drop
            if drop:
                a._sigma_cache = None
    return removed


def retention_summary(before: list[dict[str, Any]], space: Any) -> dict[str, float | int]:
    """Summarize who stayed after a fold. `before` is a list of dicts with uid,
    _peak_surprise, dt, assigned for each synthetic region."""
    kept = {int(a.uid) for a in space.attractors()}
    n = len(before)
    keep_n = len(kept)
    peaks = np.asarray([b["_peak_surprise"] for b in before], dtype=float)
    if len(peaks):
        thresh = float(np.quantile(peaks, 0.75))
    else:
        thresh = 0.0
    high = [b for b in before if b["_peak_surprise"] >= thresh]
    ordinary = [b for b in before if b["_peak_surprise"] < thresh]
    high_kept = sum(1 for b in high if int(b["uid"]) in kept)
    ord_kept = sum(1 for b in ordinary if int(b["uid"]) in kept)
    return {
        "n_before": n, "n_kept": keep_n, "keep_fraction": keep_n / max(1, n),
        "high_threshold": thresh,
        "high_n": len(high), "high_kept": high_kept,
        "high_retention": high_kept / max(1, len(high)),
        "ordinary_n": len(ordinary), "ordinary_kept": ord_kept,
        "ordinary_retention": ord_kept / max(1, len(ordinary)),
        "mean_peak_kept": float(np.mean([b["_peak_surprise"] for b in before if int(b["uid"]) in kept])) if kept else 0.0,
        "mean_peak_removed": float(np.mean([b["_peak_surprise"] for b in before if int(b["uid"]) not in kept])) if keep_n < n else 0.0,
    }
