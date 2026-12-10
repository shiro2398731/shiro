"""Nine operator classes and memory compositions (2026-12-10).

The nine classes describe how information state can change; they are not a
feature list. Memory is a composition, not a single action:

  remember = III transform + VII encode (+ I gate + V assign)
  recall   = IV associate + VII retrieve + III reconstruct + V assign (+ IX)
  maintain = II refresh + I inhibit + VII decay

No LLM, no preset phrases, no behavior change.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class OperatorClass(IntEnum):
    GATE = 1          # I: attention select, inhibit, amplify, switch
    MAINTAIN = 2      # II: refresh, rehearse, hold, protect
    TRANSFORM = 3     # III: abstract, concretize, decompose, recompose, recode
    ASSOCIATE = 4     # IV: compare, match, bind, classify, order, link, analogize
    ASSIGN = 5        # V: confidence, valence, salience, provenance
    GENERATE = 6      # VI: infer, predict, counterfactual, imagine, hypothesize
    CONSOLIDATE = 7   # VII: encode, consolidate, retrieve, reconstruct, decay
    OUTPUT = 8        # VIII: decide, plan, intend, select action, request language
    META = 9          # IX: monitor, evaluate, regulate, conflict, interrupt


CLASS_LABELS = {
    OperatorClass.GATE: "gate",
    OperatorClass.MAINTAIN: "maintain",
    OperatorClass.TRANSFORM: "transform",
    OperatorClass.ASSOCIATE: "associate",
    OperatorClass.ASSIGN: "assign",
    OperatorClass.GENERATE: "generate",
    OperatorClass.CONSOLIDATE: "consolidate",
    OperatorClass.OUTPUT: "output",
    OperatorClass.META: "meta",
}


@dataclass(frozen=True)
class OperatorRecord:
    """One cognitive action in the five-tuple form."""

    op_class: OperatorClass
    operation: str
    target: str
    structure: str
    destination: str
    time_position: str

    def to_dict(self) -> dict:
        return {
            "class": CLASS_LABELS[self.op_class],
            "operation": self.operation,
            "target": self.target,
            "structure": self.structure,
            "destination": self.destination,
            "time_position": self.time_position,
        }


def remember_plan() -> list[OperatorRecord]:
    """Remember = transform + consolidate (+ gate + assign)."""
    return [
        OperatorRecord(OperatorClass.GATE, "select", "incoming", "salience",
                       "workspace", "online"),
        OperatorRecord(OperatorClass.TRANSFORM, "recode", "incoming",
                       "form", "workspace", "online"),
        OperatorRecord(OperatorClass.CONSOLIDATE, "encode", "workspace",
                       "episodic", "long_term", "online"),
        OperatorRecord(OperatorClass.ASSIGN, "confidence", "trace",
                       "value", "long_term", "online"),
    ]


def recall_plan() -> list[OperatorRecord]:
    """Recall = associate + retrieve + reconstruct + assign (+ monitor)."""
    return [
        OperatorRecord(OperatorClass.ASSOCIATE, "cue_match", "cue", "similarity",
                       "workspace", "retrospective"),
        OperatorRecord(OperatorClass.CONSOLIDATE, "retrieve", "episodic",
                       "index", "workspace", "retrospective"),
        OperatorRecord(OperatorClass.TRANSFORM, "reconstruct", "trace",
                       "form", "workspace", "retrospective"),
        OperatorRecord(OperatorClass.ASSIGN, "provenance", "trace",
                       "source", "workspace", "retrospective"),
        OperatorRecord(OperatorClass.META, "monitor", "recall",
                       "quality", "meta", "retrospective"),
    ]


def maintain_plan() -> list[OperatorRecord]:
    """Maintain = refresh + inhibit + decay."""
    return [
        OperatorRecord(OperatorClass.MAINTAIN, "refresh", "workspace",
                       "activation", "workspace", "online"),
        OperatorRecord(OperatorClass.GATE, "inhibit", "distractor",
                       "salience", "workspace", "online"),
        OperatorRecord(OperatorClass.CONSOLIDATE, "decay", "trace",
                       "time", "long_term", "online"),
    ]


# Current MentalAction -> operator class. Kept as names to avoid a circular import.
ACTION_TO_CLASS = {
    "ATTEND": OperatorClass.GATE,
    "INHIBIT": OperatorClass.GATE,
    "ENCODE": OperatorClass.CONSOLIDATE,
    "RETRIEVE": OperatorClass.CONSOLIDATE,
    "APPRAISE": OperatorClass.ASSIGN,
    "SIMULATE": OperatorClass.GENERATE,
    "MONITOR": OperatorClass.META,
    "RECONCILE": OperatorClass.META,
    "EXPRESS": OperatorClass.OUTPUT,
}

COVERED_CLASSES = frozenset(ACTION_TO_CLASS.values())
MISSING_CLASSES = tuple(c for c in OperatorClass if c not in COVERED_CLASSES)
