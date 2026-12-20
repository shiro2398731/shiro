"""Stage II research: no-language two-option homeostatic priority sandbox.

NOT wired to live P2. The point is to test a candidate instinct policy in an
opaque A/B environment where choices produce energy/tension/novelty changes.
"""
from __future__ import annotations

from dataclasses import dataclass
import statistics

from src.L5_cognition.growth import GrowthNeed


@dataclass
class Option:
    key: str                     # opaque; policy never reads meaning from the key
    delta_energy: float
    delta_tension: float
    novelty: float               # 0..1; a new/unfamiliar place
    risk: float = 0.0            # expected harm probability (0..1)


@dataclass
class BodyState:
    energy: float = 0.8
    tension: float = 0.0
    tension_history: list | None = None
    growth: GrowthNeed | None = None

    def __post_init__(self):
        if self.tension_history is None:
            self.tension_history = []
        if self.growth is None:
            self.growth = GrowthNeed()


def median(xs):
    xs = sorted(float(x) for x in xs)
    if not xs:
        return None
    return xs[len(xs) // 2]


def choose_option(state: BodyState, options: list[Option], *, floor: float = 0.05,
                  margin: float = 0.05, growth_threshold: float = 0.6,
                  policy: str = "homeostatic", rng=None) -> Option:
    """Candidate instinct-like priority policy.

    - energy safety first: if not safe, choose the least risky energy-restoring option;
    - if tension is above own history median, choose the greatest tension relief;
    - if energy is safe and growth need is high, choose novelty (risk-penalized);
    - else choose the best energy/risk option (rest/consolidate).
    All inputs are numeric; no words/LLM are used.
    """
    if not options:
        raise ValueError("no options")
    if policy == "always_safe":
        return min(options, key=lambda o: (o.risk, -o.delta_energy))
    if policy == "always_novel":
        return max(options, key=lambda o: (o.novelty, -o.risk))
    if policy == "random":
        import random
        return (rng or random.Random()).choice(options)
    if policy != "homeostatic":
        raise ValueError(policy)
    safe = state.energy > floor + margin
    if not safe:
        # Need rest/energy before anything else; still prefer lower risk if tied.
        return max(options, key=lambda o: (o.delta_energy, -o.risk))
    med = median(state.tension_history)
    if med is not None and state.tension > med:
        # Pain/unresolved tension dominates: choose option with most negative
        # delta_tension (relief); tie-break safety.
        return max(options, key=lambda o: (-o.delta_tension, -o.risk))
    if state.growth.pressure > growth_threshold:
        # Safe enough and bored/growing: novelty beats resting; risk discount.
        return max(options, key=lambda o: (o.novelty - 0.5 * o.risk, -o.delta_tension))
    return max(options, key=lambda o: (o.delta_energy + 0.1 * o.delta_tension, -o.risk))


def step_environment(state: BodyState, option: Option, *, floor: float = 0.05,
                     growth_threshold: float = 0.6, margin: float = 0.05) -> None:
    """Apply a chosen option to the toy body and update GrowthNeed."""
    state.energy = min(1.0, max(0.0, state.energy + option.delta_energy))
    state.tension = max(0.0, state.tension + option.delta_tension)
    # GrowthNeed sees low energy as unsafe and decays; novelty satisfies it.
    state.growth.update(state.energy, floor, new_region=option.novelty > 0,
                        safe_margin=margin, attempted_leave=False)
    # keep a bounded tension history for the self-relative pain check
    state.tension_history.append(state.tension)
    if len(state.tension_history) > 64:
        del state.tension_history[:-64]


def make_options():
    """A = safe/restful, B = novel/risky. Keys are opaque to policy."""
    return [Option("A", delta_energy=0.16, delta_tension=-0.08, novelty=0.0, risk=0.0),
            Option("B", delta_energy=-0.14, delta_tension=0.22, novelty=1.0, risk=0.3)]


def run_episode(policy: str = "homeostatic", steps: int = 240, seed: int = 0):
    import random
    rng = random.Random(seed)
    state = BodyState(energy=0.8, tension=0.15, tension_history=[0.15] * 8,
                      growth=GrowthNeed(level=0.0))
    options = make_options()
    counts = {"A": 0, "B": 0}; low_energy_steps = 0; novelty = 0
    energies = []; tensions = []; growths = []
    for _ in range(steps):
        if state.energy <= 0.10:
            low_energy_steps += 1
        opt = choose_option(state, options, policy=policy, rng=rng)
        step_environment(state, opt)
        counts[opt.key] += 1
        novelty += int(opt.novelty > 0)
        energies.append(state.energy); tensions.append(state.tension); growths.append(state.growth.pressure)
    return {"policy": policy, "steps": steps, "novelty_choices": counts["B"],
            "safe_choices": counts["A"], "low_energy_steps": low_energy_steps,
            "final_energy": state.energy, "final_tension": state.tension,
            "mean_energy": statistics.mean(energies), "min_energy": min(energies),
            "mean_tension": statistics.mean(tensions), "mean_growth": statistics.mean(growths)}
