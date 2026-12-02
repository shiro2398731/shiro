r"""层内候选提交（副本模块，2026-12-02）。

设计文档 §6.1 的缺口：每层怎么知道“我有话要说”。
这里只做只读收集：每层从自己的状态产生一个 ContentNode，不写回、不决定。
工作空间再竞争。

不接 LLM/prompt；不改真机。
"""

from __future__ import annotations

from src.L5_cognition.coalition import ContentNode


def _tension_sum(st) -> float:
    return sum(float(t.amount) for t in (getattr(st.drive, "last", None) or []))


def collect_candidates(st, prev: dict, growth) -> list[ContentNode]:
    nodes: list[ContentNode] = []
    uid = getattr(getattr(st, "detector", None), "current_attractor", None)
    if uid is not None:
        nodes.append(ContentNode("L5.place", ("L5", int(uid)), 0.5, ("now",)))

    pred = st.self_model.predict(int(uid)) if uid is not None else None
    if pred is not None and uid is not None and int(pred) != int(uid):
        nodes.append(ContentNode("L1.pred", ("L1", int(pred), int(uid)),
                                 1.0, ("now",)))

    t = _tension_sum(st)
    dt = abs(t - float(prev.get("tension", t)))
    if dt > 1e-9:
        nodes.append(ContentNode("L2.state", ("L2", round(t, 3), round(dt, 3)),
                                 min(1.0, dt / 10.0), ("now",)))
    ts = getattr(st.drive, "last", None) or []
    if ts:
        top = max(ts, key=lambda x: x.amount)
        nodes.append(ContentNode("L4.drive", ("L4", int(top.a), int(top.b)),
                                 min(1.0, float(top.amount) / 100.0), ("now",)))

    rec = getattr(st, "_last_recall", None)
    path = list(getattr(rec, "path", []) or []) if rec is not None else []
    if len(path) >= 2:
        nodes.append(ContentNode("L3.recall", ("L3", int(path[0]), int(path[-1])),
                                 0.6, ("now",)))

    if growth is not None and float(getattr(growth, "pressure", 0.0)) > 0:
        nodes.append(ContentNode("L4.growth", ("G", round(float(growth.pressure), 2)),
                                 min(1.0, float(growth.pressure)), ("now",)))
    return nodes
