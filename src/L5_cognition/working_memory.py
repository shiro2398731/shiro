r"""当前情境/工作记忆（副本模块，2026-12-02）。

LIDA 的 CSM/working memory：内容进入后不立刻消失，会在后续循环里衰减，
可被刷新，也可被挤出。coalition 竞争应该能读到这些跨循环内容。

只实现存储/衰减/刷新，不接 L6、不改真机。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MemoryItem:
    key: str
    content: object
    activation: float
    tags: tuple[str, ...]
    born: int
    last: int
    hits: int = 1

    def to_dict(self) -> dict:
        return {"key": self.key, "content": self.content,
                "activation": round(float(self.activation), 6),
                "tags": list(self.tags), "born": self.born,
                "last": self.last, "hits": self.hits}


class WorkingMemory:
    def __init__(self, capacity: int = 32, decay: float = 0.85,
                 floor: float = 0.05, ttl: int = 24):
        self.capacity = int(capacity)
        self.decay_rate = float(decay)
        self.floor = float(floor)
        self.ttl = int(ttl)
        self._items: dict[str, MemoryItem] = {}

    def add(self, key: str, content: object, activation: float,
            tags: tuple[str, ...], step: int) -> MemoryItem:
        item = self._items.get(key)
        if item is None:
            item = MemoryItem(str(key), content, float(activation),
                              tuple(tags), int(step), int(step))
            self._items[key] = item
        else:
            item.activation = float(activation)
            item.last = int(step)
            item.hits += 1
        self._trim()
        return item

    def decay(self, step: int) -> None:
        for key, item in list(self._items.items()):
            item.activation *= self.decay_rate
            if (item.activation < self.floor
                    or int(step) - item.last > self.ttl):
                self._items.pop(key, None)

    def _trim(self) -> None:
        if len(self._items) <= self.capacity:
            return
        order = sorted(self._items.values(),
                       key=lambda i: (i.activation, i.last))
        for item in order[:len(self._items) - self.capacity]:
            self._items.pop(item.key, None)

    def items(self) -> list[MemoryItem]:
        return list(self._items.values())

    def by_tag(self, tag: str) -> list[MemoryItem]:
        return [i for i in self._items.values() if tag in i.tags]

    def to_dict(self) -> dict:
        return {"items": [i.to_dict() for i in self._items.values()]}
