"""Cognitive runtime skeleton: routes events, arbitrates, observes, exits."""
from __future__ import annotations

from dataclasses import dataclass, field

from .events import CognitiveEvent
from .exit import ExitLayer
from .meta import MetaLayer
from .scheduler import Arbitration, Scheduler


@dataclass
class CognitiveRuntime:
    scheduler: Scheduler = field(default_factory=Scheduler)
    meta: MetaLayer = field(default_factory=MetaLayer)
    exit_layer: ExitLayer = field(default_factory=ExitLayer)
    step: int = 0
    trace: list[dict] = field(default_factory=list)

    def submit(self, event: CognitiveEvent) -> bool:
        return self.scheduler.submit(event)

    def tick(self) -> Arbitration | None:
        self.step += 1
        arb = self.scheduler.arbitrate()
        if arb is None:
            return None
        self.meta.observe(arb)
        row = {"step": self.step, "arbitration": arb.to_dict()}
        self.trace.append(row)
        if len(self.trace) > 256:
            self.trace = self.trace[-256:]
        return arb

    def to_dict(self) -> dict:
        return {"step": self.step, "trace": self.trace,
                "meta": self.meta.metrics(),
                "pending": self.scheduler.pending_count()}
