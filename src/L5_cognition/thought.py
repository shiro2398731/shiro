"""L5 思想原子/思想流（2026-11-29）。

不是语言区，不生成人话。这里只做三件事：
1. 把关系事件变成思想原子（notice/move/surprise/unresolved）；
2. 让原子按**各自这一类**的历史分位竞争，选出一个“此刻在想的”；
3. 记住哪些已经被表达过，供 L6 以后只编码、不决定内容。

没有 prompt、没有 LLM、没有外部评分函数。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional


@dataclass
class ThoughtAtom:
    kind: str
    content: tuple[int, ...]
    first_step: int
    last_step: int
    count: int = 1
    activation: float = 1.0

    @property
    def symbol(self) -> str:
        return self.kind + ":" + ":".join(str(x) for x in self.content)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "content": list(self.content),
            "first_step": int(self.first_step),
            "last_step": int(self.last_step),
            "count": int(self.count),
            "activation": round(float(self.activation), 6),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ThoughtAtom":
        return cls(
            kind=str(d["kind"]),
            content=tuple(int(x) for x in d["content"]),
            first_step=int(d.get("first_step", 0)),
            last_step=int(d.get("last_step", 0)),
            count=int(d.get("count", 1)),
            activation=float(d.get("activation", 1.0)),
        )


class ThoughtStream:
    """她自己的思想竞争。只读输入，不碰认知状态。"""

    def __init__(self, history_per_kind: int = 128, pool_cap: int = 128):
        self.history_per_kind = int(history_per_kind)
        self.pool_cap = int(pool_cap)
        self._atoms: dict[str, ThoughtAtom] = {}
        self._hist: dict[str, list[float]] = {}
        self._expressed: set[str] = set()

    # ---------- 输入事件 ----------

    def ingest(self, kind: str, content: Iterable[int], step: int,
               activation: float = 1.0) -> ThoughtAtom:
        key_kind = str(kind)
        key_content = tuple(int(x) for x in content)
        symbol = key_kind + ":" + ":".join(str(x) for x in key_content)
        atom = self._atoms.get(symbol)
        if atom is None:
            atom = ThoughtAtom(key_kind, key_content, int(step), int(step),
                               count=1, activation=float(activation))
            self._atoms[symbol] = atom
        else:
            atom.last_step = int(step)
            atom.count += 1
            atom.activation = float(activation)
        self._hist.setdefault(key_kind, []).append(float(activation))
        if len(self._hist[key_kind]) > self.history_per_kind:
            del self._hist[key_kind][: -self.history_per_kind]
        self._trim()
        return atom

    def _trim(self) -> None:
        if len(self._atoms) <= self.pool_cap:
            return
        # 先丢“久未出现、激活低”的；排序只用于容量纪律，不参与选择。
        order = sorted(self._atoms.values(),
                       key=lambda a: (a.last_step, a.activation))
        for a in order[: len(self._atoms) - self.pool_cap]:
            self._atoms.pop(a.symbol, None)

    # ---------- 衰减/竞争 ----------

    def decay(self, step: int) -> None:
        for a in list(self._atoms.values()):
            a.activation *= 0.85
            if step - a.last_step > 24 or a.activation < 0.05:
                self._atoms.pop(a.symbol, None)

    def select(self, min_history: int = 8,
               threshold: float = 0.9,
               skip_expressed: bool = True) -> Optional[ThoughtAtom]:
        """按每一类自己的历史分位竞争；没人过线就返回 None（沉默）。

        skip_expressed：已经表达过的思想不再占住表达竞争（她想过，但说过了）。
        sparse：听到的话是稀疏事件，不能等 8 条同类历史才参与竞争。
        """
        best = None
        best_pct = -1.0
        for a in self._atoms.values():
            if skip_expressed and a.symbol in self._expressed:
                continue
            h = self._hist.get(a.kind, [])
            need = 1 if a.kind == "heard" else int(min_history)
            if len(h) < need:
                continue
            pct = sum(1 for v in h if v <= a.activation) / len(h)
            if pct > best_pct or (pct == best_pct and best is not None
                                  and a.last_step > best.last_step):
                best = a
                best_pct = pct
        if best is None or best_pct < float(threshold):
            return None
        return best

    # ---------- 表达历史 ----------

    def mark_expressed(self, atom: ThoughtAtom) -> bool:
        if atom.symbol in self._expressed:
            return False
        self._expressed.add(atom.symbol)
        return True

    @property
    def expressed(self) -> set[str]:
        return set(self._expressed)

    @property
    def atoms(self) -> list[ThoughtAtom]:
        return list(self._atoms.values())

    # ---------- 持久化 ----------

    def to_dict(self) -> dict:
        return {
            "atoms": [a.to_dict() for a in self._atoms.values()],
            "expressed": sorted(self._expressed),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ThoughtStream":
        ts = cls()
        for raw in d.get("atoms", []):
            a = ThoughtAtom.from_dict(raw)
            ts._atoms[a.symbol] = a
        ts._expressed = {str(s) for s in d.get("expressed", [])}
        for a in ts._atoms.values():
            ts._hist.setdefault(a.kind, []).append(float(a.activation))
        return ts
