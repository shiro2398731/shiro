"""External cognitive counterexample references (2026-12-10).

These are external phenomena used as boundary cases. They are NOT validation of
this framework: verified=False. A real external counterexample needs an
independent reviewer, not our own classification.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExternalCase:
    case_id: str
    phenomenon: str
    before_state: str
    trigger: str
    transition_classes: tuple[str, ...]
    structure: str
    destination: str
    failure_mode: str
    source: str
    source_level: str = "secondary_weak"
    verified: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.case_id,
            "phenomenon": self.phenomenon,
            "before": self.before_state,
            "trigger": self.trigger,
            "classes": list(self.transition_classes),
            "structure": self.structure,
            "destination": self.destination,
            "failure": self.failure_mode,
            "source": self.source,
            "source_level": self.source_level,
            "verified": self.verified,
        }


REQUIRED_FIELDS = (
    "case_id", "phenomenon", "before_state", "trigger",
    "transition_classes", "structure", "destination", "failure_mode",
    "source", "source_level",
)


def validate_case(case: ExternalCase) -> list[str]:
    missing = []
    for name in REQUIRED_FIELDS:
        value = getattr(case, name)
        if value is None or value == "" or value == ():
            missing.append(name)
    return missing


def external_cases() -> list[ExternalCase]:
    return [
        ExternalCase(
            "X1", "false memory / DRM lure",
            "a stored list and a recall cue",
            "cue activates related but unseen items",
            ("associate", "consolidate", "transform", "assign"),
            "similarity",
            "language/action",
            "reconstructed item is attributed to the original source",
            "Roediger & McDermott (1995), DOI 10.1037/0278-7393.21.4.803",
            source_level="primary",
        ),
        ExternalCase(
            "X2", "confabulation",
            "a gap in retrieved memory with a social demand",
            "gap plus pressure to answer",
            ("generate", "assign", "consolidate"),
            "causal",
            "language",
            "generated content is marked as observed",
            "Stanford Encyclopedia of Philosophy: Confabulation",
            source_level="secondary_strong",
        ),
        ExternalCase(
            "X3", "perseveration after frontal damage",
            "a previously rewarded action",
            "feedback says the action is no longer appropriate",
            ("maintain", "gate", "meta"),
            "value",
            "action",
            "inhibition and monitoring fail to switch",
            "Wikipedia: Perseveration (external secondary source)",
            source_level="secondary_weak",
        ),
        ExternalCase(
            "X4", "cognitive overload",
            "working memory near capacity",
            "multiple task demands arrive together",
            ("gate", "maintain", "meta"),
            "value",
            "scheduler/workspace",
            "priority collapse; items are lost or ignored",
            "Sweller (1988), DOI 10.1207/s15516709cog1202_4",
            source_level="primary",
        ),
        ExternalCase(
            "X5", "Zeigarnik / interrupted goal",
            "an unfinished goal",
            "interruption, then a later cue",
            ("meta", "consolidate", "output"),
            "temporal",
            "goal/action",
            "wrong task resumed; unfinished goal leaks back",
            "Wikipedia: Zeigarnik effect (external secondary source)",
            source_level="secondary_weak",
        ),
    ]


def counterexample_class_coverage() -> set[str]:
    return {c for case in external_cases() for c in case.transition_classes}
