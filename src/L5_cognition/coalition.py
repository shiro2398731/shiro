r"""LIDA 式 coalition 竞争（副本模块，2026-12-02）。

参考：LIDA 的 cognitive cycle 里，codelet 形成 coalition，coalition 竞争进入
全局工作空间；被广播的是“一束内容”，不是单个标量。

这里只实现最小机制：
- ContentNode: 一个内容节点 + activation + tags
- Coalition: 共享 tag 的两个及以上节点；activation = min(成员) * 协同增益
- 单个节点以 single_discount 折算
- 竞争：activation 最高者广播；单节点不能伪装成“多内容同时在场”

不接 LLM/prompt；不改真机；只先验证机制。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContentNode:
    key: str
    content: object
    activation: float
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Coalition:
    nodes: tuple[ContentNode, ...]
    activation: float
    tag: str

    @property
    def contents(self) -> tuple:
        return tuple(n.content for n in self.nodes)


def _coalition_activation(c: "Coalition") -> float:
    return c.activation


class CoalitionWorkspace:
    def __init__(self, single_discount: float = 0.8,
                 synergy: float = 1.2,
                 threshold: float = 0.0,
                 adaptive_threshold: bool = False,
                 threshold_quantile: float = 0.9,
                 threshold_history: int = 128):
        self.single_discount = float(single_discount)
        self.synergy = float(synergy)
        self.threshold = float(threshold)
        self.adaptive_threshold = bool(adaptive_threshold)
        self.threshold_quantile = float(threshold_quantile)
        self._act_hist = __import__("collections").deque(maxlen=int(threshold_history))

    def _by_tag(self, nodes: list[ContentNode]) -> dict[str, list[ContentNode]]:
        buckets: dict[str, list[ContentNode]] = {}
        for n in nodes:
            for tag in n.tags:
                buckets.setdefault(tag, []).append(n)
        return buckets

    def form(self, nodes: list[ContentNode]) -> list[Coalition]:
        out = []
        for tag, group in self._by_tag(nodes).items():
            # 同一 tag 下所有节点组成一束；>2 也允许，但至少 2 个。
            if len(group) < 2:
                continue
            act = min(max(0.0, n.activation) for n in group)
            act *= self.synergy * (1.0 + 0.1 * (len(group) - 2))
            out.append(Coalition(tuple(group), act, tag))
        for n in nodes:
            out.append(Coalition((n,), max(0.0, n.activation)
                                 * self.single_discount, "single"))
        return out

    def compete(self, nodes: list[ContentNode]) -> Coalition | None:
        coalitions = self.form(nodes)
        if not coalitions:
            return None
        winner = max(coalitions, key=_coalition_activation)
        thr = self.threshold
        if self.adaptive_threshold:
            self._act_hist.append(float(winner.activation))
            if len(self._act_hist) >= 8:
                vals = sorted(self._act_hist)
                idx = min(len(vals) - 1,
                          int(round(self.threshold_quantile * (len(vals) - 1))))
                thr = max(thr, vals[idx])
        if winner.activation <= thr:
            return None
        return winner


def top_coalitions(workspace: CoalitionWorkspace, nodes, k: int = 3) -> list[Coalition]:
    k = max(1, int(k))
    coalitions = []
    for c in workspace.form(nodes):
        if c.activation > workspace.threshold:
            coalitions.append(c)
    coalitions.sort(key=_coalition_activation, reverse=True)
    return coalitions[:k]
