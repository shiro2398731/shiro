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
    effective_priority: float | None = None
    aged: bool = False

    def to_dict(self) -> dict:
        return {
            "event": self.event.to_dict(),
            "operator": self.operator,
            "route": self.route,
            "executable": self.executable,
            "priority": float(self.priority),
            "effective_priority": (float(self.priority)
                                   if self.effective_priority is None
                                   else float(self.effective_priority)),
            "aged": bool(self.aged),
            "reason": self.reason,
        }


class Scheduler:
    def __init__(self, capacity: int = 128, aging_bonus: float = 0.02,
                 max_age_ticks: int | None = None):
        self.capacity = int(capacity)
        self.aging_bonus = float(aging_bonus)
        self.max_age_ticks = (None if max_age_ticks is None
                             else int(max_age_ticks))
        self._pending: list[CognitiveEvent] = []
        self._waited: dict[int, int] = {}
        self.expired = 0
        self.log: list[Arbitration] = []
        self.workspace_owner: str | None = None

    def submit(self, event: CognitiveEvent) -> bool:
        if len(self._pending) >= self.capacity:
            return False
        self._pending.append(event)
        self._waited[id(event)] = 0
        return True

    def arbitrate(self) -> Arbitration | None:
        if not self._pending:
            return None
        if self.max_age_ticks is not None:
            expired = [e for e in self._pending
                       if self._waited.get(id(e), 0) >= self.max_age_ticks]
            for event in expired:
                self._pending.remove(event)
                self._waited.pop(id(event), None)
                self.expired += 1
            if not self._pending:
                return None
        for event in self._pending:
            self._waited[id(event)] = self._waited.get(id(event), 0) + 1

        def score(event: CognitiveEvent) -> tuple:
            waited = self._waited.get(id(event), 0)
            effective = float(event.priority) + self.aging_bonus * waited
            return (effective, float(event.priority), -int(event.step),
                    event.event_id)

        best = max(self._pending, key=score)
        waited = self._waited.pop(id(best), 0)
        effective = float(best.priority) + self.aging_bonus * waited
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
        aged = bool(waited and effective > float(best.priority))
        arb = Arbitration(
            event=best,
            operator=operator,
            route=route,
            executable=executable,
            priority=float(best.priority),
            reason=reason,
            effective_priority=effective,
            aged=aged,
        )
        self.workspace_owner = best.event_id or best.source.value
        self.log.append(arb)
        return arb

    def pending_count(self) -> int:
        return len(self._pending)

    def cancel(self, event_id: str) -> bool:
        for event in list(self._pending):
            if event.event_id == event_id:
                self._pending.remove(event)
                self._waited.pop(id(event), None)
                return True
        return False

    def cancel_source(self, source) -> int:
        rows = [e for e in self._pending if e.source == source]
        for event in rows:
            self._pending.remove(event)
            self._waited.pop(id(event), None)
        return len(rows)
