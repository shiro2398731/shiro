"""Stage II candidate research: fatigue + curiosity-satiety gated exploration.

Isolated toy simulation; NOT wired to live P2 and NOT evidence about her
feelings. Decisions use numeric body-like state only, no words/LLM.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import statistics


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
                     crash_line: float = 0.02,
                     novelty_multiplier: float = 1.0) -> None:
    if explore:
        state.energy -= explore_cost
        state.curiosity = max(0.0, state.curiosity - explore_satiation)
        state.tension += explore_tension
        state.explores += 1
        # Novelty utility is reduced when already satiated; bounded >=0.2.
        state.novelty_total += max(0.2, state.curiosity) * float(novelty_multiplier)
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


def simulate_exploration_stochastic(policy: str = "fatigue_satiety",
                                    seed: int = 0, steps: int = 240,
                                    initial_energy: float = 0.25,
                                    initial_curiosity: float = 1.0,
                                    explore_cost: float = 0.22,
                                    rest_recovery: float = 0.10,
                                    noise: float = 0.03,
                                    novelty_noise: float = 0.25,
                                    energy_threshold: float = 0.40,
                                    curiosity_threshold: float = 0.35) -> ExplorationState:
    """Multi-seed/noise variant: cost/recovery and novelty utility jittered."""
    rng = random.Random(int(seed))
    state = ExplorationState(energy=float(initial_energy),
                             curiosity=float(initial_curiosity))
    for _ in range(int(steps)):
        ex = should_explore(state, policy, energy_threshold=energy_threshold,
                            curiosity_threshold=curiosity_threshold)
        jitter = rng.uniform(-float(noise), float(noise))
        novelty_mult = max(0.2, 1.0 + rng.uniform(-float(novelty_noise), float(novelty_noise)))
        cost = max(0.02, explore_cost + jitter) if ex else explore_cost
        recovery = rest_recovery if ex else max(0.02, rest_recovery + jitter)
        step_exploration(state, ex, explore_cost=cost, rest_recovery=recovery,
                         novelty_multiplier=novelty_mult)
    return state


def sweep_exploration_stochastic(policy: str = "fatigue_satiety",
                                 seeds=range(20), **kwargs) -> dict:
    runs = [simulate_exploration_stochastic(policy, seed=s, **kwargs) for s in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_explores": statistics.fmean(r.explores for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_final_energy": statistics.fmean(r.energy for r in runs),
            "mean_novelty_total": statistics.fmean(r.novelty_total for r in runs)}


def sweep_initial_energies(policy: str = "fatigue_satiety",
                           energies=(0.15, 0.25, 0.40, 0.60, 0.80),
                           **kwargs) -> dict:
    """Run the noisy multi-seed sweep across several initial-energy regimes."""
    return {float(e): sweep_exploration_stochastic(
                policy, initial_energy=float(e), **kwargs)
            for e in energies}
