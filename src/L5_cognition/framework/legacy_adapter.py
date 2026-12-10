"""Adapter from legacy P2 heard text into the six-layer framework."""
from __future__ import annotations

from dataclasses import dataclass

from .events import CognitiveEvent, EventSource
from .executor import OperatorContext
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
