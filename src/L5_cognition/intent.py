r"""workspace → intent（副本模块，2026-12-02）。

KAINE 的硬闸：workspace 未达到发布阈值时 inhibited=True，
所有动作层不产生 intent；只有没被抑制的广播才能招募动作。

这里只实现最小链：
- coalition is None -> no intent
- 广播里含 growth 且安全 -> leave intent
- 否则 -> hold intent
不接 L6/LLM/prompt；不改真机。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    kind: str
    reason: str


def select_intent(coalition, energy: float, floor: float,
                  growth_pressure: float) -> Intent | None:
    if coalition is None:
        return None
    safe = float(energy) > float(floor) + 0.05
    keys = {n.key for n in coalition.nodes}
    if safe and "L4.growth" in keys and float(growth_pressure) > 0.25:
        return Intent("leave", "growth")
    return Intent("hold", "broadcast")
