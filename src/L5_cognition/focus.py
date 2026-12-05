"""Limited focus resource (2026-12-05).

Attention is a resource, not an action by itself. RECALL spends it; HOLD
recovers it; when it is empty, the capability is unavailable but not forced.
No health/energy threshold is involved.
"""
from __future__ import annotations


class Focus:
    def __init__(self, level: float = 1.0):
        self.level = float(level)
        self.clamp()

    def clamp(self) -> None:
        self.level = max(0.0, min(1.0, float(self.level)))

    def available(self) -> bool:
        return self.level > 0.0

    def spend(self, amount: float) -> float:
        self.level -= float(amount)
        self.clamp()
        return self.level

    def recover(self, amount: float) -> float:
        self.level += float(amount)
        self.clamp()
        return self.level
