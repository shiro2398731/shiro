"""Cognitive runtime skeleton: routes events, arbitrates, executes, observes, exits."""
from __future__ import annotations

from dataclasses import dataclass, field

from .events import CognitiveEvent
from .clock import InternalClock
from .executor import OperatorContext, OperatorExecutor, OperatorResult
from .exit import ExitLayer
from .meta import MetaLayer
from .scheduler import Arbitration, Scheduler


@dataclass
class CognitiveRuntime:
    scheduler: Scheduler = field(default_factory=Scheduler)
    meta: MetaLayer = field(default_factory=MetaLayer)
    exit_layer: ExitLayer = field(default_factory=ExitLayer)
    executor: OperatorExecutor = field(default_factory=OperatorExecutor)
    clock: InternalClock = field(default_factory=InternalClock)
    step: int = 0
    trace: list[dict] = field(default_factory=list)
    outbox: list[CognitiveEvent] = field(default_factory=list)
    last_result: OperatorResult | None = None

    def submit(self, event: CognitiveEvent) -> bool:
        return self.scheduler.submit(event)

    def poll_clock(self, now: float) -> Arbitration | None:
        """Route one due internal-time event, if any, then tick once."""
        event = self.clock.poll(now)
        if event is None:
            return None
        self.submit(event)
        return self.tick()

    def enqueue_clock(self, now: float):
        """Submit at most one due clock event without ticking.

        This avoids the double-tick trap: poll_clock()'s internal tick can
        consume a higher-priority output event, then the caller's tick
        overwrites last_result with the clock event.
        """
        event = self.clock.poll(now)
        if event is None:
            return None
        self.submit(event)
        return event

    def _execute_payload(self, payload, arb_operator: str, step: int):
        if not isinstance(payload, dict):
            return None
        record = payload.get("record")
        inputs = payload.get("inputs") or []
        context = payload.get("context")
        if record is None:
            return None
        actual = str(record.op_class.name).lower()
        if arb_operator is None or actual != str(arb_operator):
            raise ValueError(
                f"arbitration operator={arb_operator} != record={actual}")
        if context is None:
            context = OperatorContext(step=step)
        return self.executor.execute(record, inputs, context)

    def tick(self) -> Arbitration | None:
        self.step += 1
        arb = self.scheduler.arbitrate()
        if arb is None:
            return None
        self.meta.observe(arb)
        result = None
        try:
            result = self._execute_payload(
                arb.event.payload, arb.operator, self.step)
        except Exception as exc:  # noqa: BLE001
            result = None
            error = f"execute_error:{type(exc).__name__}:{exc}"
        else:
            error = ""
        if result is not None:
            self.last_result = result
            if result.exit_request is not None:
                self.exit_layer.submit(result.exit_request)
            self.outbox.extend(result.emitted)
        row = {
            "step": self.step,
            "arbitration": arb.to_dict(),
            "result": (None if result is None else result.to_dict()),
            "execute_error": error,
        }
        self.trace.append(row)
        if len(self.trace) > 256:
            self.trace = self.trace[-256:]
        return arb

    def to_dict(self) -> dict:
        return {
            "step": self.step,
            "trace": self.trace,
            "meta": self.meta.metrics(),
            "pending": self.scheduler.pending_count(),
            "outbox": len(self.outbox),
            "exit_pending": len(self.exit_layer.pending),
        }
