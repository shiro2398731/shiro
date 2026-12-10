"""Composition: concrete tasks are factor combinations, not new modules."""
from __future__ import annotations

from dataclasses import dataclass

from src.L5_cognition.operators import CLASS_LABELS, OperatorRecord


@dataclass(frozen=True)
class Composition:
    name: str
    steps: tuple[OperatorRecord, ...]

    def classes(self) -> list[str]:
        return [CLASS_LABELS[r.op_class] for r in self.steps]

    def to_dict(self) -> dict:
        return {"name": self.name, "classes": self.classes(),
                "steps": [r.to_dict() for r in self.steps]}


def compose(name: str, steps) -> Composition:
    rows = tuple(steps)
    if not rows:
        raise ValueError("composition requires at least one step")
    if not all(isinstance(r, OperatorRecord) for r in rows):
        raise TypeError("composition steps must be OperatorRecord")
    return Composition(name=name, steps=rows)
