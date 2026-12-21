"""Stage II candidate toy: care-seeking vs self-soothing under caregiver reliability.

Isolated sandbox only; NOT wired to live P2 / no LLM. Policies:
- always_self: self-soothe when fear high
- always_seek: seek caregiver when fear high
- trust: learn caregiver response rate from own attempts (pseudo-prior + epsilon
  exploration); seek if estimated reliability >= .5 else self-soothe.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import statistics


@dataclass
class CareState:
    energy: float
    fear: float
    low_energy_steps: int = 0
    crashes: int = 0
    high_fear_steps: int = 0
    unmet_integral: float = 0.0
    seeks: int = 0
    self_soothes: int = 0
    rests: int = 0
    care_successes: int = 0


def simulate_care_seeking(policy: str = "trust", seed: int = 0, steps: int = 400, *,
                          p_care: float = 0.85, switch_to: float | None = None,
                          switch_step: int = 200, drift_f: float = 0.035,
                          drift_e: float = 0.012, cost_self: float = 0.04,
                          relief_self: float = 0.10, cost_seek: float = 0.01,
                          relief_care: float = 0.24, penalty_fail: float = 0.04,
                          trust_epsilon: float = 0.05,
                          trust_prior_n: float = 2.0,
                          trust_window_k: int = 4,
                          dual_success_threshold: int | None = None) -> CareState:
    rng = random.Random(int(seed))
    s = CareState(energy=rng.uniform(0.5, 0.9), fear=rng.uniform(0.1, 0.4))
    recent_care = []
    long_success = 0.0
    long_trials = 0.0
    fast_mode = False
    for step in range(int(steps)):
        pc = p_care if (switch_to is None or step < switch_step) else switch_to
        s.energy = max(0.0, min(1.0, s.energy - drift_e + rng.uniform(-0.005, 0.005)))
        s.fear = max(0.0, min(1.0, s.fear + drift_f + rng.uniform(-0.01, 0.01)))
        if s.energy < 0.18:
            action = "rest"
        elif s.fear >= 0.4:
            if policy == "always_self":
                action = "self"
            elif policy == "always_seek":
                action = "seek"
            elif policy == "trust":
                est = (s.care_successes + 0.5 * trust_prior_n) / (s.seeks + trust_prior_n)
                if rng.random() < trust_epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            elif policy == "trust_window":
                est = (statistics.fmean(recent_care) if recent_care else 0.5)
                if rng.random() < trust_epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            elif policy == "trust_dual":
                if fast_mode and recent_care:
                    est = statistics.fmean(recent_care)
                else:
                    est = (long_success + 0.5 * trust_prior_n) / (long_trials + trust_prior_n)
                if rng.random() < trust_epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            else:
                raise ValueError(f"unknown policy: {policy}")
        else:
            action = "rest"
        if action == "rest":
            s.energy = min(1.0, s.energy + 0.10)
            s.fear = max(0.0, s.fear - 0.02)
            s.rests += 1
        elif action == "self":
            s.energy = max(0.0, s.energy - cost_self)
            s.fear = max(0.0, s.fear - relief_self)
            s.self_soothes += 1
        else:
            s.seeks += 1
            s.energy = max(0.0, s.energy - cost_seek)
            if rng.random() < pc:
                s.care_successes += 1
                long_success += 1.0
                s.fear = max(0.0, s.fear - relief_care)
                recent_care.append(1.0)
            else:
                s.fear = min(1.0, s.fear + penalty_fail)
                recent_care.append(0.0)
            long_trials += 1.0
            if len(recent_care) > int(trust_window_k):
                del recent_care[:-int(trust_window_k)]
            if policy == "trust_dual" and len(recent_care) >= int(trust_window_k):
                recent_sum = sum(recent_care)
                if recent_sum == 0:
                    fast_mode = True
                elif recent_sum >= (int(dual_success_threshold) if dual_success_threshold is not None
                                    else max(1, int(trust_window_k) - 1)):
                    long_success = recent_sum
                    long_trials = float(len(recent_care))
                    fast_mode = False
        s.low_energy_steps += int(s.energy <= 0.20)
        s.crashes += int(s.energy <= 0.02)
        s.high_fear_steps += int(s.fear >= 0.70)
        s.unmet_integral += max(0.0, s.fear - 0.60)
    return s


def summarize_care_seeking(policy: str = "trust", seeds=range(40), **kwargs) -> dict:
    runs = [simulate_care_seeking(policy, seed=i, **kwargs) for i in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_fear": statistics.fmean(r.fear for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_high_fear_steps": statistics.fmean(r.high_fear_steps for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_seeks": statistics.fmean(r.seeks for r in runs),
            "mean_self_soothes": statistics.fmean(r.self_soothes for r in runs),
            "mean_care_successes": statistics.fmean(r.care_successes for r in runs)}


def trust_epsilon_sweep(epsilons=(0.05, 0.10, 0.15, 0.20, 0.30),
                        seeds=range(40)) -> dict:
    """Exploration-rate tradeoff for trust: reliable/unreliable/down/up cases."""
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    return {float(eps): {name: summarize_care_seeking("trust", seeds=seeds, trust_epsilon=float(eps), **kw)
                         for name, kw in cases.items()}
            for eps in epsilons}


def trust_memory_comparison(seeds=range(40), epsilon: float = 0.05) -> dict:
    """All-history Beta trust vs recent-window trust (K=4 and K=8)."""
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "trust_all_history": summarize_care_seeking("trust", seeds=seeds, trust_epsilon=epsilon, **kw),
            "trust_window_4": summarize_care_seeking("trust_window", seeds=seeds, trust_epsilon=epsilon, trust_window_k=4, **kw),
            "trust_window_8": summarize_care_seeking("trust_window", seeds=seeds, trust_epsilon=epsilon, trust_window_k=8, **kw),
        }
    return out


def trust_window_sweep(windows=(2, 3, 4, 6, 8, 12, 20), seeds=range(40),
                       epsilon: float = 0.05) -> dict:
    """Window-size sensitivity for sliding-window trust across four cases."""
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    return {int(k): {name: summarize_care_seeking(
        "trust_window", seeds=seeds, trust_epsilon=epsilon, trust_window_k=int(k), **kw)
        for name, kw in cases.items()} for k in windows}


def trust_policy_comparison(seeds=range(40), epsilon: float = 0.05) -> dict:
    """All-history, short-window, and dual-memory change-detection trust."""
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "all_history": summarize_care_seeking("trust", seeds=seeds, trust_epsilon=epsilon, **kw),
            "window_2": summarize_care_seeking("trust_window", seeds=seeds, trust_epsilon=epsilon, trust_window_k=2, **kw),
            "window_4": summarize_care_seeking("trust_window", seeds=seeds, trust_epsilon=epsilon, trust_window_k=4, **kw),
            "dual_k4": summarize_care_seeking("trust_dual", seeds=seeds, trust_epsilon=epsilon, trust_window_k=4, **kw),
        }
    return out


def trust_dual_threshold_sweep(seeds=range(40), epsilon: float = 0.05) -> dict:
    """Dual-memory success-threshold sensitivity for (window_k, threshold)."""
    configs = [(4, 2), (4, 3), (4, 4), (3, 2)]
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    out = {}
    for k, thr in configs:
        out[(k, thr)] = {
            name: summarize_care_seeking("trust_dual", seeds=seeds, trust_epsilon=epsilon,
                                         trust_window_k=k, dual_success_threshold=thr, **kw)
            for name, kw in cases.items()
        }
    return out
