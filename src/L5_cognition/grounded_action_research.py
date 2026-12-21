"""Isolated body-state -> nonverbal action proxy (NOT wired to live P2; no LLM).

This is a tiny pure-function boundary harness for future shadow comparisons:
- action selection is a deterministic function of body scalars only
  (energy, fear, curiosity, caution);
- an optional `utterance` argument is deliberately ignored so tests can
  demonstrate invariance to word labels. That invariance is by construction
  and is NOT evidence about live P2, inner experience, or real drives.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BodyState:
    energy: float
    fear: float
    curiosity: float
    caution: float = 0.0


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def drive_profile(state: BodyState) -> dict:
    """Continuous pressures derived only from body state; all in [0,1]."""
    e, c = _clamp01(state.energy), _clamp01(state.curiosity)
    fc = _clamp01(state.fear + state.caution)
    can_act = _clamp01((e - 0.22) / 0.78)
    curiosity_pressure = _clamp01((c - 0.35) / 0.65)
    return {
        "rest_pressure": _clamp01((0.35 - e) / 0.35),
        "safety_pressure": fc,
        "curiosity_pressure": curiosity_pressure,
        "explore_pressure": curiosity_pressure * can_act * _clamp01((1.0 - fc) / 0.45),
        "safe_probe_pressure": curiosity_pressure * can_act * _clamp01((fc - 0.35) / 0.55),
    }


def state_to_action(state: BodyState, utterance: str | None = None) -> str:
    """Choose a nonverbal action code from body state; utterance is ignored by design."""
    _ = utterance  # intentionally not an input to the decision
    e, c = _clamp01(state.energy), _clamp01(state.curiosity)
    fc = _clamp01(state.fear + state.caution)
    if e <= 0.12:
        return "rest_collapsed"
    if e <= 0.35:
        return "rest"
    if fc >= 0.45:
        if e > 0.22 and c > 0.35:
            return "safe_probe"
        return "avoid"
    if c > 0.35:
        return "explore"
    return "rest"


def trace_actions(states, utterance: str | None = None) -> list[str]:
    return [state_to_action(s, utterance) for s in states]
