"""Turn a recalled path into one action target.

Pure function; no side effects. The caller decides whether to use it.
"""
from __future__ import annotations


def recalled_target(recall, attrs, current_uid):
    """Return a recalled region uid different from the current one.

    Recall.path holds attractor-list indices in activation order. The first
    one is the cue's own match, so guidance starts at path[1].
    """
    if recall is None:
        return None
    path = list(getattr(recall, "path", []) or [])
    if len(path) < 2:
        return None
    cur = None if current_uid is None else int(current_uid)
    for idx in path[1:]:
        try:
            i = int(idx)
        except (TypeError, ValueError):
            continue
        if i < 0 or i >= len(attrs):
            continue
        uid = int(getattr(attrs[i], "uid", -1))
        if uid >= 0 and uid != cur:
            return uid
    return None
