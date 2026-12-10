"""Meta layer: observes arbitration; may request an interrupt."""
from __future__ import annotations

from dataclasses import dataclass, field

from .events import CognitiveEvent, EventSource
from .scheduler import Arbitration


@dataclass
class MetaLayer:
    observations: list[dict] = field(default_factory=list)
    interrupts: list[dict] = field(default_factory=list)

    def observe(self, arb: Arbitration) -> dict:
        row = {
            "operator": arb.operator,
            "source": arb.event.source.value,
            "priority": float(arb.priority),
            "reason": arb.reason,
        }
        self.observations.append(row)
        if len(self.observations) > 256:
            self.observations = self.observations[-256:]
        return row

    def request_interrupt(self, reason: str, step: int = 0) -> CognitiveEvent:
        row = {"reason": reason, "step": int(step)}
        self.interrupts.append(row)
        return CognitiveEvent(
            source=EventSource.META_REQUEST,
            payload={"interrupt": reason},
            priority=1.0,
            event_id=f"meta:{step}:{len(self.interrupts)}",
            step=step,
            note="meta_interrupt",
        )

    def metrics(self) -> dict:
        return {"observations": len(self.observations),
                "interrupts": len(self.interrupts)}
