"""Stage I research: capacity forgetting policies for her living state space.

Read-only / isolated experiments. No live P2 state and no terrain.py behavior is
changed; candidates operate on temporary StateSpace copies from tests/tools.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .terrain import FOLD_BATCH_DIVISOR, MIN_ASSIGN_FOR_INTERVAL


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
