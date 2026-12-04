"""Turn a recalled path into one action target.

Recall.path stores region uids (not attractor-list indices). This function
only returns a uid that still exists and is not the current one.
"""
from __future__ import annotations


def recalled_target(recall, attrs, current_uid):
    """Return a recalled region uid different from the current one."""
    if recall is None:
        return None
    path = list(getattr(recall, "path", []) or [])
    if len(path) < 2:
        return None
    cur = None if current_uid is None else int(current_uid)
    known = set()
    for a in attrs:
        try:
            known.add(int(getattr(a, "uid", -1)))
        except (TypeError, ValueError):
            continue
    for uid in path[1:]:
        try:
            u = int(uid)
        except (TypeError, ValueError):
            continue
        if u != cur and u in known:
            return u
    return None
