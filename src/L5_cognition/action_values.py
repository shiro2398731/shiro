"""Action values learned from prediction hits (2026-12-05).

All actions start at the same value. The learner gets no bonus for choosing
RECALL; it can only discover whether RECALL predicts the next state better.
No health/energy threshold is involved.
"""
from __future__ import annotations

import random


class ActionValues:
    def __init__(self, actions, alpha: float = 0.2, explore: float = 0.25):
        self.actions = tuple(int(a) for a in actions)
        self.alpha = float(alpha)
        self.explore = float(explore)
        self.value = {a: 0.0 for a in self.actions}
        self.count = {a: 0 for a in self.actions}

    def choose(self, available, rng):
        acts = [int(a) for a in available if int(a) in self.value]
        if not acts:
            return None
        # No action-specific prior; exploration is generic.
        if rng.random() < self.explore or all(self.count[a] == 0 for a in acts):
            return int(rng.choice(acts))
        return max(acts, key=lambda a: (self.value[a], -self.count[a]))

    def observe(self, action: int, reward: float, scale: float = 1.0) -> None:
        a = int(action)
        if a not in self.value:
            return
        self.count[a] += 1
        s = max(0.0, min(1.0, float(scale)))
        if s <= 0.0:
            return
        self.value[a] += self.alpha * s * (float(reward) - self.value[a])

    def observe_error(self, action: int, prediction_error: float,
                      scale: float = 1.0) -> None:
        self.observe(action, -float(prediction_error), scale=scale)

    def to_dict(self) -> dict:
        return {"value": {str(k): float(v) for k, v in self.value.items()},
                "count": {str(k): int(v) for k, v in self.count.items()}}

    @classmethod
    def from_dict(cls, data: dict) -> "ActionValues":
        actions = []
        for k in (data or {}).get("value", {}):
            try:
                actions.append(int(k))
            except (TypeError, ValueError):
                continue
        obj = cls(actions or (0, 1, 2))
        for k in list(obj.value):
            obj.value[k] = float((data.get("value") or {}).get(str(k), obj.value[k]))
            obj.count[k] = int((data.get("count") or {}).get(str(k), 0))
        return obj
