"""Exit layer: structured action/language requests, no LLM dependency."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ExitKind(str, Enum):
    ACTION = "action"
    LANGUAGE = "language"


@dataclass
class ExitRequest:
    kind: ExitKind
    payload: Any
    provenance: str = "cognitive"
    step: int = 0

    def to_dict(self) -> dict:
        return {"kind": self.kind.value, "provenance": self.provenance,
                "step": int(self.step)}


@dataclass
class ExitLayer:
    pending: list[ExitRequest] = field(default_factory=list)

    def submit(self, request: ExitRequest) -> None:
        self.pending.append(request)

    def drain(self) -> list[ExitRequest]:
        rows = list(self.pending)
        self.pending.clear()
        return rows
