"""Internal time source with throttling, merge and priority decay."""
from __future__ import annotations

from dataclasses import dataclass, field

from .events import CognitiveEvent, EventSource


@dataclass
class InternalClock:
    interval: float = 1.0
    base_priority: float = 0.2
    priority_floor: float = 0.01
    priority_decay: float = 0.01
    decay_curve: str = "linear"
    _next_due: float | None = field(default=None, init=False)
    _last_emit: float | None = field(default=None, init=False)
    _merged: int = field(default=0, init=False)

    def __post_init__(self):
        if self.interval <= 0:
            raise ValueError("interval must be > 0")
        if self.priority_floor < 0:
            raise ValueError("priority_floor must be >= 0")
        if self.decay_curve != "linear":
            raise ValueError("only linear decay is supported")

    def contract(self) -> dict:
        return {
            "interval": float(self.interval),
            "base_priority": float(self.base_priority),
            "priority_floor": float(self.priority_floor),
            "priority_decay": float(self.priority_decay),
            "decay_curve": self.decay_curve,
            "poll_limit": 1,
            "merge": "count",
        }

    @property
    def last_emit(self) -> float | None:
        return self._last_emit

    def poll(self, now: float) -> CognitiveEvent | None:
        """Emit at most one merged INTERNAL_TIME event per poll."""
        if self._next_due is None:
            self._next_due = float(now) + float(self.interval)
            return None
        if float(now) < self._next_due:
            return None
        missed = int((float(now) - float(self._next_due)) // self.interval) + 1
        self._next_due += missed * float(self.interval)
        self._merged = missed
        self._last_emit = float(now)
        priority = max(float(self.priority_floor),
                       float(self.base_priority)
                       - float(self.priority_decay) * float(missed))
        return CognitiveEvent(
            source=EventSource.INTERNAL_TIME,
            payload={"merged": missed},
            priority=priority,
            event_id=f"clock:{now:.6f}",
            step=0,
            note="internal_time",
        )

    def merged(self) -> int:
        return self._merged
