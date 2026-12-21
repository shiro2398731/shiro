"""Stage II candidate research: urgency-weighted arbitration of energy/tension/curiosity.

Isolated toy only; NOT wired to live P2 / no LLM. Actions and needs are
numeric; no words. Fixed-priority baseline uses thresholds; urgency policy
normalizes deficits and picks the most urgent need, with a low-energy safety
override. This is a mechanism sandbox, not evidence about her feelings.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import statistics


@dataclass
class NeedState:
    energy: float
    tension: float = 0.3
    curiosity: float = 0.5
    rests: int = 0
    soothes: int = 0
    explores: int = 0
    low_energy_steps: int = 0
    crashes: int = 0
    high_tension_steps: int = 0
    unmet_integral: float = 0.0


def choose_action(state: NeedState, policy: str) -> str:
    """Return 'rest' | 'soothe' | 'explore' from numeric state only."""
    if policy == "fixed":
        if state.energy < 0.35:
            return "rest"
        if state.tension > 0.65:
            return "soothe"
        if state.curiosity > 0.45:
            return "explore"
        return "rest"
    if policy == "urgency":
        if state.energy < 0.18:  # safety override
            return "rest"
        urgency = {
            "rest": max(0.0, (0.45 - state.energy) / 0.45),
            "soothe": max(0.0, (state.tension - 0.30) / 0.70),
            "explore": max(0.0, (state.curiosity - 0.25) / 0.75),
        }
        action = max(urgency, key=urgency.get)
        return action if urgency[action] >= 0.08 else "rest"
    raise ValueError(f"unknown policy: {policy}")


def step_need(state: NeedState, action: str, rng: random.Random | None = None) -> None:
    # small drift; rng optional for deterministic no-noise use
    jitter = (lambda s: rng.uniform(-s, s)) if rng is not None else (lambda s: 0.0)
    state.energy = max(0.0, min(1.0, state.energy - 0.02 + jitter(0.01)))
    state.tension = max(0.0, min(1.0, state.tension + 0.02 + jitter(0.01)))
    state.curiosity = max(0.0, min(1.0, state.curiosity + 0.015 + jitter(0.01)))
    if action == "rest":
        state.energy = min(1.0, state.energy + 0.18)
        state.tension = max(0.0, state.tension - 0.02)
        state.curiosity = min(1.0, state.curiosity + 0.03)
        state.rests += 1
    elif action == "soothe":
        state.tension = max(0.0, state.tension - 0.25)
        state.energy = max(0.0, state.energy - 0.05)
        state.curiosity = min(1.0, state.curiosity + 0.02)
        state.soothes += 1
    elif action == "explore":
        state.curiosity = max(0.0, state.curiosity - 0.28)
        state.energy = max(0.0, state.energy - 0.12)
        state.tension = min(1.0, state.tension + 0.08)
        state.explores += 1
    else:
        raise ValueError(action)
    state.low_energy_steps += int(state.energy <= 0.20)
    state.crashes += int(state.energy <= 0.02)
    state.high_tension_steps += int(state.tension >= 0.80)
    state.unmet_integral += max(0.0, state.tension - 0.70) + max(0.0, state.curiosity - 0.60)


def simulate_need_priority(policy: str = "urgency", seed: int = 0,
                           steps: int = 300) -> NeedState:
    rng = random.Random(int(seed))
    state = NeedState(energy=rng.uniform(0.35, 0.95),
                      tension=rng.uniform(0.0, 0.9),
                      curiosity=rng.uniform(0.1, 0.95))
    for _ in range(int(steps)):
        action = choose_action(state, policy)
        step_need(state, action, rng)
    return state


def summarize_need_runs(policy: str = "urgency", seeds=range(20)) -> dict:
    runs = [simulate_need_priority(policy, s) for s in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_tension": statistics.fmean(r.tension for r in runs),
            "mean_high_tension_steps": statistics.fmean(r.high_tension_steps for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_soothes": statistics.fmean(r.soothes for r in runs),
            "mean_explores": statistics.fmean(r.explores for r in runs)}
