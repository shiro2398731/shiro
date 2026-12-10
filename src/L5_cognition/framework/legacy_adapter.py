"""Adapter from legacy P2 heard text into the six-layer framework."""
from __future__ import annotations

from dataclasses import dataclass

from .composition import CompositionRunner, compose
from .events import CognitiveEvent, EventSource
from .executor import OperatorContext, OperatorExecutor
from .exit import ExitKind, ExitRequest
from .state import InfoState, RepresentationKind
from src.L5_cognition.operators import OperatorClass, OperatorRecord


@dataclass
class LegacyAdapter:
    """Translate, do not decide: P2 still owns the old behavior."""

    def heard_event(self, text: str, step: int,
                    handle: str | None = None) -> CognitiveEvent:
        h = handle or f"heard:{step}"
        state = InfoState(content=str(text), handle=h,
                          kind=RepresentationKind.ATOM, provenance="heard")
        record = OperatorRecord(
            OperatorClass.TRANSFORM, "recode", "heard", "none",
            "workspace", "online")
        return CognitiveEvent(
            source=EventSource.PERCEPTION,
            payload={"record": record, "inputs": [state],
                     "context": OperatorContext(step=step)},
            priority=0.5,
            event_id=f"heard:{step}:{h}",
            step=step,
            note="legacy_heard",
        )

    def language_text(self, request: ExitRequest | None) -> str | None:
        if request is None or request.kind != ExitKind.LANGUAGE:
            return None
        payload = request.payload or {}
        if isinstance(payload, dict):
            content = payload.get("content")
            return None if content is None else str(content)
        return None


@dataclass
class FrameworkOutputBridge:
    """Old-cycle candidate text must pass through the new exit path."""

    executor: OperatorExecutor | None = None

    def language_request(self, text: str, step: int = 0) -> str | None:
        if not str(text or "").strip():
            return None
        transform = OperatorRecord(
            OperatorClass.TRANSFORM, "recode", "target", "none",
            "workspace", "online")
        output = OperatorRecord(
            OperatorClass.OUTPUT, "language", "target", "none",
            "workspace", "online")
        plan = compose("legacy-language-exit", [transform, output])
        result = CompositionRunner(self.executor or OperatorExecutor()).run(
            plan, [InfoState(content=str(text), handle=f"legacy:{step}",
                             kind=RepresentationKind.ATOM,
                             provenance="legacy_candidate")],
            context=OperatorContext(step=step))
        if not result.ok or not result.exit_requests:
            return None
        return LegacyAdapter().language_text(result.exit_requests[-1])

    def output_event(self, text: str, step: int) -> CognitiveEvent:
        """Direct framework output event for the live integration scaffold."""
        record = OperatorRecord(
            OperatorClass.OUTPUT, "language", "target", "none",
            "workspace", "online")
        state = InfoState(content=str(text), handle=f"framework:{step}",
                          kind=RepresentationKind.ATOM,
                          provenance="framework_live")
        return CognitiveEvent(
            source=EventSource.PERCEPTION,
            payload={"record": record, "inputs": [state],
                     "context": OperatorContext(step=step)},
            priority=0.6,
            event_id=f"framework:{step}",
            step=step,
            note="framework_live_output",
        )
