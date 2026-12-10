"""Event-source contract (six required sources)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventSource(str, Enum):
    PERCEPTION = "perception"
    INTERNAL_TIME = "internal_time"
    MEMORY_ACTIVATION = "memory_activation"
    GOAL_TENSION = "goal_tension"
    CONFLICT_SIGNAL = "conflict_signal"
    META_REQUEST = "meta_request"


EVENT_TO_OPERATOR = {
    EventSource.PERCEPTION: "gate",
    EventSource.INTERNAL_TIME: "maintain",
    EventSource.MEMORY_ACTIVATION: "associate",
    EventSource.GOAL_TENSION: "assign",
    EventSource.CONFLICT_SIGNAL: "meta",
    EventSource.META_REQUEST: "meta",
}


@dataclass
class CognitiveEvent:
    source: EventSource
    payload: Any = None
    priority: float = 0.5
    event_id: str = ""
    step: int = 0
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "source": self.source.value,
            "priority": float(self.priority),
            "event_id": self.event_id,
            "step": int(self.step),
            "note": self.note,
        }
