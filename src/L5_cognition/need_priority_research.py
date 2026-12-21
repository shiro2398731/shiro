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
    rest_gain_ema: float = 0.16
    rest_gain_updates: int = 0
    action_loss_ema: float = 0.10
    rest_tension_ema: float = 0.0


def choose_action(state: NeedState, policy: str, *,
                  safety_override: float = 0.18,
                  fixed_rest: float = 0.35) -> str:
    """Return 'rest' | 'soothe' | 'explore' from numeric state only."""
    if policy == "fixed":
        if state.energy < fixed_rest:
            return "rest"
        if state.tension > 0.65:
            return "soothe"
        if state.curiosity > 0.45:
            return "explore"
        return "rest"
    if policy == "urgency":
        if state.energy < safety_override:  # safety override
            return "rest"
        urgency = {
            "rest": max(0.0, (0.45 - state.energy) / 0.45),
            "soothe": max(0.0, (state.tension - 0.30) / 0.70),
            "explore": max(0.0, (state.curiosity - 0.25) / 0.75),
        }
        action = max(urgency, key=urgency.get)
        return action if urgency[action] >= 0.08 else "rest"
    if policy == "adaptive":
        # Estimate rest recovery and raise the safety floor when recovery is
        # poor; threshold in [.18,.42]. Uses only observed numeric rest gains.
        override = min(0.42, max(0.18, 0.18 + 3.0 * (0.16 - state.rest_gain_ema)))
        return choose_action(state, "urgency", safety_override=override,
                             fixed_rest=fixed_rest)
    if policy == "adaptive_ratio":
        # Multi-signal safety floor: compare observed non-rest action energy
        # loss against observed rest recovery. High cost/recovery ratio raises
        # the rest floor; benign regimes stay near the low .18 floor.
        ratio = state.action_loss_ema / max(0.01, state.rest_gain_ema)
        override = min(0.42, max(0.18, 0.18 + 0.5 * max(0.0, ratio - 0.55)))
        return choose_action(state, "urgency", safety_override=override,
                             fixed_rest=fixed_rest)
    if policy == "adaptive_ratio_tension":
        # Experimental third signal: observed net tension rise during rest.
        # Negative-result candidate in toy stress tests: raising the energy
        # floor did not fix tension-driven exhaustion; kept to document limit.
        ratio = state.action_loss_ema / max(0.01, state.rest_gain_ema)
        override = min(0.42, max(0.18, 0.18 + 0.5 * max(0.0, ratio - 0.55)
                                 + 2.0 * max(0.0, state.rest_tension_ema - 0.008)))
        return choose_action(state, "urgency", safety_override=override,
                             fixed_rest=fixed_rest)
    raise ValueError(f"unknown policy: {policy}")


def step_need(state: NeedState, action: str, rng: random.Random | None = None, *,
              drift_e: float = 0.02, drift_t: float = 0.02, drift_c: float = 0.015,
              rest_e: float = 0.18, rest_t: float = 0.02, rest_c: float = 0.03,
              soothe_t: float = 0.25, soothe_e: float = 0.05,
              explore_e: float = 0.12, explore_c: float = 0.28,
              explore_t: float = 0.08) -> None:
    # small drift; rng optional for deterministic no-noise use
    jitter = (lambda s: rng.uniform(-s, s)) if rng is not None else (lambda s: 0.0)
    energy_before_drift = state.energy
    tension_before_drift = state.tension
    state.energy = max(0.0, min(1.0, state.energy - drift_e + jitter(0.01)))
    state.tension = max(0.0, min(1.0, state.tension + drift_t + jitter(0.01)))
    state.curiosity = max(0.0, min(1.0, state.curiosity + drift_c + jitter(0.01)))
    if action == "rest":
        state.energy = min(1.0, state.energy + rest_e)
        state.tension = max(0.0, state.tension - rest_t)
        state.curiosity = min(1.0, state.curiosity + rest_c)
        state.rests += 1
        # Only learn from untruncated rest gains (ignore rest capped at 1.0).
        if energy_before_drift < 0.9:
            observed = max(0.0, min(0.25, state.energy - energy_before_drift))
            state.rest_gain_ema = 0.85 * state.rest_gain_ema + 0.15 * observed
            state.rest_gain_updates += 1
        observed_tension = max(-0.1, min(0.15, state.tension - tension_before_drift))
        state.rest_tension_ema = 0.85 * state.rest_tension_ema + 0.15 * observed_tension
    elif action == "soothe":
        state.tension = max(0.0, state.tension - soothe_t)
        state.energy = max(0.0, state.energy - soothe_e)
        state.curiosity = min(1.0, state.curiosity + 0.02)
        state.soothes += 1
    elif action == "explore":
        state.curiosity = max(0.0, state.curiosity - explore_c)
        state.energy = max(0.0, state.energy - explore_e)
        state.tension = min(1.0, state.tension + explore_t)
        state.explores += 1
    else:
        raise ValueError(action)
    if action != "rest" and energy_before_drift < 0.95:
        observed_loss = max(0.0, min(0.4, energy_before_drift - state.energy))
        state.action_loss_ema = 0.85 * state.action_loss_ema + 0.15 * observed_loss
    state.low_energy_steps += int(state.energy <= 0.20)
    state.crashes += int(state.energy <= 0.02)
    state.high_tension_steps += int(state.tension >= 0.80)
    state.unmet_integral += max(0.0, state.tension - 0.70) + max(0.0, state.curiosity - 0.60)


def simulate_need_priority(policy: str = "urgency", seed: int = 0,
                           steps: int = 300, *,
                           drift_e: float = 0.02, drift_t: float = 0.02,
                           drift_c: float = 0.015, rest_e: float = 0.18,
                           rest_t: float = 0.02, rest_c: float = 0.03,
                           soothe_t: float = 0.25, soothe_e: float = 0.05,
                           explore_e: float = 0.12, explore_c: float = 0.28,
                           explore_t: float = 0.08,
                           safety_override: float = 0.18,
                           fixed_rest: float = 0.35) -> NeedState:
    rng = random.Random(int(seed))
    state = NeedState(energy=rng.uniform(0.35, 0.95),
                      tension=rng.uniform(0.0, 0.9),
                      curiosity=rng.uniform(0.1, 0.95))
    for _ in range(int(steps)):
        if policy == "adaptive":
            adaptive_override = min(0.42, max(0.18, 0.18 + 3.0 * (0.16 - state.rest_gain_ema)))
            action = choose_action(state, "urgency", safety_override=adaptive_override,
                                   fixed_rest=fixed_rest)
        else:
            action = choose_action(state, policy, safety_override=safety_override,
                                   fixed_rest=fixed_rest)
        step_need(state, action, rng, drift_e=drift_e, drift_t=drift_t,
                  drift_c=drift_c, rest_e=rest_e, rest_t=rest_t, rest_c=rest_c,
                  soothe_t=soothe_t, soothe_e=soothe_e, explore_e=explore_e,
                  explore_c=explore_c, explore_t=explore_t)
    return state


def summarize_need_runs(policy: str = "urgency", seeds=range(20), **kwargs) -> dict:
    runs = [simulate_need_priority(policy, s, **kwargs) for s in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_tension": statistics.fmean(r.tension for r in runs),
            "mean_high_tension_steps": statistics.fmean(r.high_tension_steps for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_soothes": statistics.fmean(r.soothes for r in runs),
            "mean_explores": statistics.fmean(r.explores for r in runs),
            "mean_rest_gain_ema": statistics.fmean(r.rest_gain_ema for r in runs),
            "mean_action_loss_ema": statistics.fmean(r.action_loss_ema for r in runs),
            "mean_rest_tension_ema": statistics.fmean(r.rest_tension_ema for r in runs)}


def harsh_tension_ablations(seeds=range(20)) -> dict:
    """Compare intervention points in the tension-drift stress toy.
    Tests whether adapting signals/thresholds helps vs changing relief
    efficiency / rest relief / upstream tension drift."""
    base = dict(drift_t=0.05, rest_t=0.01, soothe_t=0.20)
    scenarios = {
        "fixed": ("fixed", base),
        "urgency": ("urgency", base),
        "urgency_override35": ("urgency", dict(base, safety_override=0.35)),
        "cheaper_soothe": ("urgency", dict(base, soothe_e=0.02)),
        "rest_more_relief": ("urgency", dict(base, rest_t=0.06)),
        "slower_drift": ("urgency", dict(base, drift_t=0.03)),
        "stronger_soothe": ("urgency", dict(base, soothe_t=0.30)),
        "cheap_plus_rest_relief": ("urgency", dict(base, soothe_e=0.02, rest_t=0.06)),
    }
    return {name: summarize_need_runs(policy, seeds=seeds, **kw)
            for name, (policy, kw) in scenarios.items()}
