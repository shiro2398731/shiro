"""Scheduler: one arbitration record per tick."""
from __future__ import annotations

from dataclasses import dataclass

from .events import EVENT_TO_OPERATOR, CognitiveEvent


@dataclass(frozen=True)
class Arbitration:
    event: CognitiveEvent
    operator: str | None
    route: str
    executable: bool
    priority: float
    reason: str

    def to_dict(self) -> dict:
        return {
            "event": self.event.to_dict(),
            "operator": self.operator,
            "route": self.route,
            "executable": self.executable,
            "priority": float(self.priority),
            "reason": self.reason,
        }


class Scheduler:
    def __init__(self, capacity: int = 128):
        self.capacity = int(capacity)
        self._pending: list[CognitiveEvent] = []
        self.log: list[Arbitration] = []
        self.workspace_owner: str | None = None

    def submit(self, event: CognitiveEvent) -> bool:
        if len(self._pending) >= self.capacity:
            return False
        self._pending.append(event)
        return True

    def arbitrate(self) -> Arbitration | None:
        if not self._pending:
            return None
        best = max(self._pending,
                   key=lambda e: (float(e.priority), -int(e.step), e.event_id))
        self._pending.remove(best)
        route = EVENT_TO_OPERATOR[best.source]
        actual = None
        payload = best.payload
        if isinstance(payload, dict):
            record = payload.get("record")
            op_class = getattr(record, "op_class", None)
            if op_class is not None:
                actual = str(op_class.name).lower()
        operator = actual
        executable = actual is not None
        reason = "payload_operator" if actual else "no_payload_record"
        arb = Arbitration(
            event=best,
            operator=operator,
            route=route,
            executable=executable,
            priority=float(best.priority),
            reason=reason,
        )
        self.workspace_owner = best.event_id or best.source.value
        self.log.append(arb)
        return arb

    def pending_count(self) -> int:
        return len(self._pending)
