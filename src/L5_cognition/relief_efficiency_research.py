"""Stage II candidate toy: learn which relief action gives relief per energy cost.

Isolated sandbox only; NOT wired to live P2 / no LLM. Agent learns action
efficiency from numeric before/after changes (tension relief / energy cost)
and chooses the higher-efficiency relief when soothing is most urgent.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import random
import statistics


@dataclass
class ReliefEnv:
    heavy_cost: float
    heavy_relief: float
    light_cost: float
    light_relief: float


ENV_HEAVY_EXPENSIVE = ReliefEnv(0.08, 0.32, 0.02, 0.20)   # A: light more efficient
ENV_HEAVY_EFFICIENT = ReliefEnv(0.03, 0.32, 0.08, 0.16)   # B: heavy more efficient


@dataclass
class ReliefState:
    energy: float
    tension: float
    low_energy_steps: int = 0
    crashes: int = 0
    high_tension_steps: int = 0
    unmet_integral: float = 0.0
    rests: int = 0
    reliefs: int = 0
    heavy_uses: int = 0
    light_uses: int = 0
    eff_heavy: float = 4.0
    eff_light: float = 4.0
    samples_heavy: int = 0
    samples_light: int = 0
    heavy_early: int = 0
    light_early: int = 0
    heavy_late: int = 0
    light_late: int = 0
    probe_budget: int = 0
    window_heavy: list = field(default_factory=list)
    window_light: list = field(default_factory=list)
    reliefs_since_heavy: int = 0
    reliefs_since_light: int = 0
    relief_log: list = field(default_factory=list)


def simulate_relief(policy: str = "learn", env: ReliefEnv = ENV_HEAVY_EXPENSIVE,
                    seed: int = 0, steps: int = 400, *,
                    env_after: ReliefEnv | None = None,
                    switch_step: int | None = None,
                    env_schedule: list[tuple[int, ReliefEnv]] | None = None,
                    drift_energy: float = 0.05, drift_tension: float = 0.045,
                    rest_energy: float = 0.08, rest_tension: float = 0.002,
                    low_energy_floor: float = 0.18, explore_prob: float = 0.06,
                    window_k: int = 4,
                    staleness_weight: float = 0.15) -> ReliefState:
    rng = random.Random(int(seed))
    s = ReliefState(energy=rng.uniform(0.3, 0.85), tension=rng.uniform(0.2, 0.8))
    for step in range(int(steps)):
        if env_schedule:
            cur_env = env
            for _start, _env in env_schedule:
                if step >= int(_start):
                    cur_env = _env
        else:
            cur_env = (env if env_after is None or switch_step is None or step < switch_step
                       else env_after)
        # drift first (unknown to agent), then choose an action
        s.energy = max(0.0, min(1.0, s.energy - drift_energy + rng.uniform(-0.01, 0.01)))
        s.tension = max(0.0, min(1.0, s.tension + drift_tension + rng.uniform(-0.01, 0.01)))
        u_rest = max(0.0, (0.45 - s.energy) / 0.45)
        u_tension = max(0.0, (s.tension - 0.30) / 0.70)
        action = "rest"
        if s.energy >= low_energy_floor and u_tension > u_rest and u_tension >= 0.05:
            if policy == "max_relief":
                action = "heavy"
            elif policy in ("learn", "learn_reset", "learn_window", "learn_window_stale"):
                if s.samples_heavy < 1:
                    action = "heavy"
                elif s.samples_light < 1:
                    action = "light"
                elif policy in ("learn_window", "learn_window_stale"):
                    if rng.random() < explore_prob:
                        action = rng.choice(["heavy", "light"])
                    else:
                        eh = statistics.fmean(s.window_heavy) if s.window_heavy else 4.0
                        el = statistics.fmean(s.window_light) if s.window_light else 4.0
                        if policy == "learn_window_stale":
                            eh += staleness_weight * s.reliefs_since_heavy
                            el += staleness_weight * s.reliefs_since_light
                        action = "heavy" if eh >= el else "light"
                elif policy == "learn_reset" and s.probe_budget > 0:
                    s.probe_budget -= 1
                    action = rng.choice(["heavy", "light"])
                elif rng.random() < explore_prob:
                    action = rng.choice(["heavy", "light"])
                else:
                    action = "heavy" if s.eff_heavy >= s.eff_light else "light"
            else:
                raise ValueError(f"unknown policy: {policy}")
        e0, t0 = s.energy, s.tension
        if action == "rest":
            s.energy = min(1.0, s.energy + rest_energy)
            s.tension = max(0.0, s.tension - rest_tension)
            s.rests += 1
        else:
            cost = cur_env.heavy_cost if action == "heavy" else cur_env.light_cost
            relief = cur_env.heavy_relief if action == "heavy" else cur_env.light_relief
            s.energy = max(0.0, s.energy - cost)
            s.tension = max(0.0, s.tension - relief)
            s.reliefs += 1
            s.relief_log.append((step, action))
            eff = max(0.0, t0 - s.tension) / max(0.005, e0 - s.energy)
            if action == "heavy":
                prev_eff = s.eff_heavy if s.samples_heavy >= 2 else None
                s.heavy_uses += 1
                s.eff_heavy = eff if s.samples_heavy < 1 else 0.85 * s.eff_heavy + 0.15 * eff
                s.samples_heavy += 1
                if (policy == "learn_reset" and prev_eff is not None
                        and abs(eff - prev_eff) / max(abs(prev_eff), 0.01) > 0.30):
                    s.eff_heavy = 4.0; s.eff_light = 4.0; s.probe_budget = 4
                if policy in ("learn_window", "learn_window_stale"):
                    s.window_heavy.append(eff)
                    if len(s.window_heavy) > int(window_k):
                        del s.window_heavy[:-int(window_k)]
                    s.eff_heavy = statistics.fmean(s.window_heavy)
                s.reliefs_since_heavy = 0
                s.reliefs_since_light += 1
                if switch_step is not None and step >= switch_step:
                    s.heavy_late += 1
                else:
                    s.heavy_early += 1
            else:
                prev_eff = s.eff_light if s.samples_light >= 2 else None
                s.light_uses += 1
                s.eff_light = eff if s.samples_light < 1 else 0.85 * s.eff_light + 0.15 * eff
                s.samples_light += 1
                if (policy == "learn_reset" and prev_eff is not None
                        and abs(eff - prev_eff) / max(abs(prev_eff), 0.01) > 0.30):
                    s.eff_heavy = 4.0; s.eff_light = 4.0; s.probe_budget = 4
                if policy in ("learn_window", "learn_window_stale"):
                    s.window_light.append(eff)
                    if len(s.window_light) > int(window_k):
                        del s.window_light[:-int(window_k)]
                    s.eff_light = statistics.fmean(s.window_light)
                s.reliefs_since_light = 0
                s.reliefs_since_heavy += 1
                if switch_step is not None and step >= switch_step:
                    s.light_late += 1
                else:
                    s.light_early += 1
        s.low_energy_steps += int(s.energy <= 0.20)
        s.crashes += int(s.energy <= 0.02)
        s.high_tension_steps += int(s.tension >= 0.80)
        s.unmet_integral += max(0.0, s.tension - 0.70)
    return s


def summarize_relief(policy: str = "learn", env: ReliefEnv = ENV_HEAVY_EXPENSIVE,
                     seeds=range(20), **kwargs) -> dict:
    runs = [simulate_relief(policy, env, seed=s, **kwargs) for s in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_tension": statistics.fmean(r.tension for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_high_tension_steps": statistics.fmean(r.high_tension_steps for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_reliefs": statistics.fmean(r.reliefs for r in runs),
            "mean_heavy_uses": statistics.fmean(r.heavy_uses for r in runs),
            "mean_light_uses": statistics.fmean(r.light_uses for r in runs),
            "mean_eff_heavy": statistics.fmean(r.eff_heavy for r in runs),
            "mean_eff_light": statistics.fmean(r.eff_light for r in runs),
            "mean_heavy_early": statistics.fmean(r.heavy_early for r in runs),
            "mean_light_early": statistics.fmean(r.light_early for r in runs),
            "mean_heavy_late": statistics.fmean(r.heavy_late for r in runs),
            "mean_light_late": statistics.fmean(r.light_late for r in runs)}


def staleness_weight_sweep(weights=(0.0, 0.05, 0.10, 0.15, 0.20, 0.30),
                           seeds=range(20)) -> dict:
    """Sensitivity of stale-action bonus weight: static A/B and two reversals."""
    out = {}
    base = dict(explore_prob=0.12, window_k=3)
    for w in weights:
        w = float(w)
        policy = "learn_window" if w <= 0.0 else "learn_window_stale"
        kw = dict(base, **({"staleness_weight": w} if policy == "learn_window_stale" else {}))
        out[w] = {
            "static_A": summarize_relief(policy, ENV_HEAVY_EXPENSIVE, seeds=seeds, **kw),
            "static_B": summarize_relief(policy, ENV_HEAVY_EFFICIENT, seeds=seeds, **kw),
            "A_to_B": summarize_relief(policy, ENV_HEAVY_EXPENSIVE, seeds=seeds,
                                       env_after=ENV_HEAVY_EFFICIENT, switch_step=200, **kw),
            "B_to_A": summarize_relief(policy, ENV_HEAVY_EFFICIENT, seeds=seeds,
                                       env_after=ENV_HEAVY_EXPENSIVE, switch_step=200, **kw),
        }
    return out


def simulate_random_switch(policy: str = "learn_window_stale", seed: int = 0,
                           steps: int = 2000, burn_in: int = 300,
                           min_block: int = 40, max_block: int = 100,
                           explore_prob: float = 0.12, window_k: int = 3,
                           staleness_weight: float = 0.15):
    """Random non-stationary A<->B switching; return (state, choice_quality).
    After burn_in, a relief choice is 'good' if it uses the currently cheaper
    efficiency option (light in A, heavy in B)."""
    envs = [ENV_HEAVY_EXPENSIVE, ENV_HEAVY_EFFICIENT]
    rng = random.Random(int(seed))
    cur_index = 0
    starts = [0]
    env_indices = [cur_index]
    schedule = []
    start = 0
    while start < int(steps):
        start += rng.randint(int(min_block), int(max_block))
        if start >= int(steps):
            break
        cur_index = 1 - cur_index
        schedule.append((start, envs[cur_index]))
        starts.append(start)
        env_indices.append(cur_index)
    state = simulate_relief(policy, envs[0], seed=seed, steps=steps,
                            env_schedule=schedule, explore_prob=explore_prob,
                            window_k=window_k, staleness_weight=staleness_weight)
    good = bad = 0
    for st, act in state.relief_log:
        if st < int(burn_in):
            continue
        bi = max(i for i, s in enumerate(starts) if s <= st)
        optimal = "light" if env_indices[bi] == 0 else "heavy"
        if act == optimal:
            good += 1
        else:
            bad += 1
    return state, {"good": good, "bad": bad,
                   "mismatch_rate": bad / max(1, good + bad),
                   "reliefs_after_burn": good + bad}
