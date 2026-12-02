r"""成长需要（副本优先，2026-12-02）。

不是奖励函数里的 bonus：
- 安全时，长期没有新区域 -> growth level 上升（内部压力）；
- 到新区域 -> level 下降（满足）；
- 不安全时 -> level 下降（先保命，没余力成长）。

它只是一个状态；策略怎么用它另说。

Run tests: .\.venv\Scripts\python.exe tests\test_growth_need.py
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GrowthNeed:
    level: float = 0.0
    rise: float = 0.02
    satisfy_drop: float = 0.6
    unsafe_decay: float = 0.02
    stale_decay: float = 0.01

    def clamp(self) -> None:
        self.level = max(0.0, min(1.0, float(self.level)))

    def update(self, energy: float, floor: float, new_region: bool,
               safe_margin: float = 0.05,
               attempted_leave: bool = False) -> float:
        safe = float(energy) > float(floor) + float(safe_margin)
        if not safe:
            self.level -= self.unsafe_decay
        elif new_region:
            self.level -= self.satisfy_drop
        elif attempted_leave:
            # 走了却没到新区域：成长没被满足，压力衰减，避免无限催走。
            self.level -= self.stale_decay
        else:
            self.level += self.rise * (1.0 - self.level)
        self.clamp()
        return self.level

    @property
    def pressure(self) -> float:
        return float(self.level)

    def to_dict(self) -> dict:
        return {"level": round(float(self.level), 6)}

    @classmethod
    def from_dict(cls, d: dict) -> "GrowthNeed":
        return cls(level=float(d.get("level", 0.0)))
