"""Stage II candidate research: fatigue + curiosity-satiety gated exploration.

Isolated toy simulation; NOT wired to live P2 and NOT evidence about her
feelings. Decisions use numeric body-like state only, no words/LLM.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ExplorationState:
    energy: float = 0.25
    curiosity: float = 1.0
    tension: float = 0.0
    explores: int = 0
    rests: int = 0
    low_energy_steps: int = 0
    crashes: int = 0
    novelty_total: float = 0.0


def should_explore(state: ExplorationState, policy: str, *,
                   energy_threshold: float = 0.40,
                   curiosity_threshold: float = 0.35) -> bool:
    if policy == "always_explore":
        return True
    if policy == "energy_only":
        return state.energy > energy_threshold
    if policy == "curiosity_only":
        return state.curiosity > curiosity_threshold
    if policy == "fatigue_satiety":
        return (state.energy > energy_threshold
                and state.curiosity > curiosity_threshold)
    raise ValueError(f"unknown policy: {policy}")


def step_exploration(state: ExplorationState, explore: bool, *,
                     explore_cost: float = 0.22,
                     explore_satiation: float = 0.30,
                     explore_tension: float = 0.10,
                     rest_recovery: float = 0.10,
                     rest_curiosity_recovery: float = 0.10,
                     rest_relief: float = 0.06,
                     low_energy_line: float = 0.20,
                     crash_line: float = 0.02) -> None:
    if explore:
        state.energy -= explore_cost
        state.curiosity = max(0.0, state.curiosity - explore_satiation)
        state.tension += explore_tension
        state.explores += 1
        # Novelty utility is reduced when already satiated; bounded >=0.2.
        state.novelty_total += max(0.2, state.curiosity)
    else:
        state.energy += rest_recovery
        state.curiosity = min(1.0, state.curiosity + rest_curiosity_recovery)
        state.tension = max(0.0, state.tension - rest_relief)
        state.rests += 1
    state.energy = max(0.0, min(1.0, state.energy))
    state.tension = max(0.0, state.tension)
    if state.energy <= low_energy_line:
        state.low_energy_steps += 1
    if state.energy <= crash_line:
        state.crashes += 1


def simulate_exploration_fatigue(policy: str = "fatigue_satiety",
                                 steps: int = 240,
                                 initial_energy: float = 0.25,
                                 initial_curiosity: float = 1.0,
                                 **kwargs) -> ExplorationState:
    state = ExplorationState(energy=float(initial_energy),
                             curiosity=float(initial_curiosity))
    for _ in range(int(steps)):
        ex = should_explore(state, policy,
                            energy_threshold=kwargs.get("energy_threshold", 0.40),
                            curiosity_threshold=kwargs.get("curiosity_threshold", 0.35))
        step_kwargs = {k: v for k, v in kwargs.items()
                       if k not in ("energy_threshold", "curiosity_threshold")}
        step_exploration(state, ex, **step_kwargs)
    return state
