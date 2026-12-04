"""Turn a recalled path into one action target.

Recall.path stores region uids (not attractor-list indices). Candidates are
ranked by recall weight; recently used recall targets are avoided when another
valid candidate exists. No health/energy threshold is involved.
"""
from __future__ import annotations


def recalled_strength(recall) -> float:
    """How strongly the recalled chain is activated (0 when empty)."""
    if recall is None:
        return 0.0
    weights = list(getattr(recall, "weights", []) or [])
    if len(weights) < 2:
        return 0.0
    vals = []
    for w in weights[1:]:
        try:
            x = float(w)
        except (TypeError, ValueError):
            continue
        if x > 0:
            vals.append(x)
    return float(sum(vals)) if vals else 0.0


def recalled_target(recall, attrs, current_uid, avoid=()):
    """Return a recalled region uid different from current and recent targets."""
    if recall is None:
        return None
    path = list(getattr(recall, "path", []) or [])
    weights = list(getattr(recall, "weights", []) or [])
    if len(path) < 2:
        return None
    cur = None if current_uid is None else int(current_uid)
    avoid_set = set()
    for x in avoid or ():
        try:
            avoid_set.add(int(x))
        except (TypeError, ValueError):
            continue
    known = set()
    for a in attrs:
        try:
            known.add(int(getattr(a, "uid", -1)))
        except (TypeError, ValueError):
            continue

    candidates = []
    for i, uid in enumerate(path[1:], start=1):
        try:
            u = int(uid)
        except (TypeError, ValueError):
            continue
        if u == cur or u not in known:
            continue
        w = float(weights[i]) if i < len(weights) else 0.0
        candidates.append((w, i, u))
    if not candidates:
        return None
    # Prefer non-recent; among those, highest recall weight; then path order.
    fresh = [c for c in candidates if c[2] not in avoid_set]
    pool = fresh or candidates
    pool.sort(key=lambda c: (-c[0], c[1]))
    return pool[0][2]
