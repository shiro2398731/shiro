"""Information-state representation contract (six-layer framework)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Destination(str, Enum):
    WORKSPACE = "workspace"
    LONG_TERM = "long_term"
    ACTION = "action"
    LANGUAGE = "language"
    META = "meta"
    DISCARD = "discard"


class Structure(str, Enum):
    SIMILARITY = "similarity"
    CATEGORY = "category"
    CAUSAL = "causal"
    TEMPORAL = "temporal"
    VALUE = "value"
    SOURCE = "source"
    NONE = "none"


class TimePosition(str, Enum):
    ONLINE = "online"
    RETROSPECTIVE = "retrospective"
    PROSPECTIVE = "prospective"
    COUNTERFACTUAL = "counterfactual"


class RepresentationKind(str, Enum):
    ATOM = "atom"
    SEQUENCE = "sequence"
    RELATION = "relation"
    TRACE = "trace"
    GOAL = "goal"
    MARKER = "marker"


@dataclass
class InfoState:
    """The only thing operators may read/write."""

    content: Any
    handle: str = ""
    confidence: float = 0.5
    valence: float = 0.0
    salience: float = 0.5
    provenance: str = "internal"
    context: tuple[str, ...] = ()
    destination: Destination = Destination.WORKSPACE
    time_position: TimePosition = TimePosition.ONLINE
    structure: Structure = Structure.NONE
    kind: RepresentationKind = RepresentationKind.ATOM
    refs: tuple[str, ...] = ()
    version: int = 1
    mutable: bool = True
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "handle": self.handle,
            "kind": self.kind.value,
            "refs": list(self.refs),
            "version": int(self.version),
            "mutable": bool(self.mutable),
            "confidence": float(self.confidence),
            "valence": float(self.valence),
            "salience": float(self.salience),
            "provenance": self.provenance,
            "context": list(self.context),
            "destination": self.destination.value,
            "time_position": self.time_position.value,
            "structure": self.structure.value,
        }
