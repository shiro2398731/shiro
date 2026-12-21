"""Stage II isolated toy: secure-base care seeking x exploration x fatigue.

NOT wired to live P2 / no LLM. Energy/fear/curiosity body; rest, self-soothe,
seek caregiver, or explore (novelty with small harm chance). Random threat shocks
raise fear. Policies: no_care (always self-soothe when afraid), always_seek,
trust_window (K=4 recent caregiver outcomes, epsilon=.05 exploration).
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import statistics


@dataclass
class SecureBaseState:
    energy: float
    fear: float
    curiosity: float
    low_energy_steps: int = 0
    crashes: int = 0
    high_fear_steps: int = 0
    unmet_integral: float = 0.0
    rests: int = 0
    seeks: int = 0
    self_soothes: int = 0
    care_successes: int = 0
    explores: int = 0
    novelty_total: float = 0.0
    harms: int = 0
    threats: int = 0


def simulate_secure_base(policy: str = "trust_window", seed: int = 0, steps: int = 400, *,
                         p_care: float = 0.85, switch_to: float | None = None,
                         switch_step: int = 200, epsilon: float = 0.05, window_k: int = 4,
                         drift_f: float = 0.006, drift_e: float = 0.014,
                         drift_c: float = 0.025, p_threat: float = 0.08,
                         explore_harm: float = 0.06, rest_e: float = 0.05,
                         self_e: float = 0.05, self_relief: float = 0.10,
                         seek_e: float = 0.015, seek_relief: float = 0.24,
                         trust_discount: float = 0.95) -> SecureBaseState:
    rng = random.Random(int(seed))
    s = SecureBaseState(energy=rng.uniform(0.45, 0.85), fear=rng.uniform(0.05, 0.35),
                        curiosity=rng.uniform(0.3, 0.8))
    recent = []
    long_success = 0.0
    long_trials = 0.0
    fast_mode = False
    disc_success = 0.0
    disc_fail = 0.0
    for step in range(int(steps)):
        pc = p_care if (switch_to is None or step < switch_step) else switch_to
        s.energy = max(0.0, min(1.0, s.energy - drift_e + rng.uniform(-0.005, 0.005)))
        s.fear = max(0.0, min(1.0, s.fear + drift_f + rng.uniform(-0.008, 0.008)))
        s.curiosity = max(0.0, min(1.0, s.curiosity + drift_c + rng.uniform(-0.008, 0.008)))
        if rng.random() < p_threat:
            s.fear = min(1.0, s.fear + 0.28)
            s.threats += 1
        if s.energy < 0.20:
            action = "rest"
        elif s.fear >= 0.42:
            if policy == "no_care":
                action = "self"
            elif policy == "always_seek":
                action = "seek"
            elif policy == "trust_window":
                est = statistics.fmean(recent) if recent else 0.5
                if rng.random() < epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            elif policy == "trust_dual":
                if fast_mode and recent:
                    est = statistics.fmean(recent)
                else:
                    est = (long_success + 0.5 * 2.0) / (long_trials + 2.0)
                if rng.random() < epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            elif policy == "trust_dual_window":
                if len(recent) >= 2:
                    short_mean = statistics.fmean(recent[-2:])
                    long_mean = statistics.fmean(recent)
                    if short_mean == 0 and long_mean >= 0.5:
                        est = 0.0
                    elif short_mean == 1 and long_mean < 0.5:
                        est = 1.0
                    else:
                        est = long_mean
                else:
                    est = 0.5
                if rng.random() < epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            elif policy == "trust_discount":
                est = (disc_success + 0.5 * 2.0) / (disc_success + disc_fail + 2.0)
                if rng.random() < epsilon:
                    action = "seek"
                else:
                    action = "seek" if est >= 0.5 else "self"
            else:
                raise ValueError(f"unknown policy: {policy}")
        elif s.curiosity >= 0.40 and s.energy > 0.26:
            action = "explore"
        else:
            action = "rest"
        if action == "rest":
            s.energy = min(1.0, s.energy + rest_e)
            s.fear = max(0.0, s.fear - 0.025)
            s.rests += 1
        elif action == "self":
            s.energy = max(0.0, s.energy - self_e)
            s.fear = max(0.0, s.fear - self_relief)
            s.self_soothes += 1
        elif action == "seek":
            s.seeks += 1
            s.energy = max(0.0, s.energy - seek_e)
            if rng.random() < pc:
                s.care_successes += 1
                long_success += 1.0
                disc_success = trust_discount * disc_success + 1.0
                disc_fail = trust_discount * disc_fail
                s.fear = max(0.0, s.fear - seek_relief)
                recent.append(1.0)
            else:
                disc_success = trust_discount * disc_success
                disc_fail = trust_discount * disc_fail + 1.0
                s.fear = min(1.0, s.fear + 0.04)
                recent.append(0.0)
            long_trials += 1.0
            if len(recent) > int(window_k):
                del recent[:-int(window_k)]
            if policy == "trust_dual" and len(recent) >= int(window_k):
                recent_sum = sum(recent)
                if recent_sum == 0:
                    fast_mode = True
                elif recent_sum >= 2:
                    long_success = recent_sum
                    long_trials = float(len(recent))
                    fast_mode = False
        else:
            s.explores += 1
            s.energy = max(0.0, s.energy - 0.08)
            s.curiosity = max(0.0, s.curiosity - 0.16)
            s.novelty_total += 0.14
            if rng.random() < explore_harm:
                s.fear = min(1.0, s.fear + 0.10)
                s.harms += 1
                s.novelty_total += 0.02
            else:
                s.novelty_total += 0.08
        s.low_energy_steps += int(s.energy <= 0.20)
        s.crashes += int(s.energy <= 0.02)
        s.high_fear_steps += int(s.fear >= 0.70)
        s.unmet_integral += max(0.0, s.fear - 0.60) + max(0.0, s.curiosity - 0.80)
    return s


def summarize_secure_base(policy: str = "trust_window", seeds=range(40), **kwargs) -> dict:
    runs = [simulate_secure_base(policy, seed=i, **kwargs) for i in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_fear": statistics.fmean(r.fear for r in runs),
            "mean_curiosity": statistics.fmean(r.curiosity for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_high_fear_steps": statistics.fmean(r.high_fear_steps for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_seeks": statistics.fmean(r.seeks for r in runs),
            "mean_self_soothes": statistics.fmean(r.self_soothes for r in runs),
            "mean_care_successes": statistics.fmean(r.care_successes for r in runs),
            "mean_explores": statistics.fmean(r.explores for r in runs),
            "mean_novelty_total": statistics.fmean(r.novelty_total for r in runs),
            "mean_harms": statistics.fmean(r.harms for r in runs)}


def secure_base_policy_comparison(seeds=range(40)) -> dict:
    """Compare no_care, window K4/K2, and dual-memory threshold2 across cases."""
    cases = {
        "reliable": dict(p_care=0.85),
        "unreliable": dict(p_care=0.15),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85),
    }
    return {case: {
        "no_care": summarize_secure_base("no_care", seeds=seeds, **kw),
        "always_seek": summarize_secure_base("always_seek", seeds=seeds, **kw),
        "window_4": summarize_secure_base("trust_window", seeds=seeds, window_k=4, **kw),
        "window_2": summarize_secure_base("trust_window", seeds=seeds, window_k=2, **kw),
        "dual_t2": summarize_secure_base("trust_dual", seeds=seeds, window_k=4, **kw),
    } for case, kw in cases.items()}


def threat_frequency_sweep(threats=(0.03, 0.08, 0.15), seeds=range(40)) -> dict:
    """Reliable caregiver (.85): effect of ambient threat frequency on policies."""
    out = {}
    for pt in threats:
        out[float(pt)] = {}
        for p in ("no_care", "always_seek", "trust_window"):
            out[float(pt)][p] = summarize_secure_base(
                p, seeds=seeds, p_care=0.85, p_threat=float(pt))
    return out


def window_size_case_sweep(windows=(2, 4, 8, 12), seeds=range(40)) -> dict:
    """Trust-window size K across steady reliable mid/high threat, unreliable, and switches."""
    cases = {
        "reliable_mid": dict(p_care=0.85, p_threat=0.08),
        "reliable_high": dict(p_care=0.85, p_threat=0.15),
        "unreliable_mid": dict(p_care=0.15, p_threat=0.08),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15, p_threat=0.08),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85, p_threat=0.08),
    }
    out = {}
    for k in windows:
        out[int(k)] = {}
        for case, kw in cases.items():
            out[int(k)][case] = summarize_secure_base("trust_window", seeds=seeds, window_k=int(k), **kw)
    return out


def multi_window_policy_comparison(seeds=range(40)) -> dict:
    """K4 vs K12 vs K12+2-sample change override across steady/high/switch cases."""
    cases = {
        "reliable_mid": dict(p_care=0.85, p_threat=0.08),
        "reliable_high": dict(p_care=0.85, p_threat=0.15),
        "unreliable_mid": dict(p_care=0.15, p_threat=0.08),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15, p_threat=0.08),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85, p_threat=0.08),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "window_4": summarize_secure_base("trust_window", seeds=seeds, window_k=4, **kw),
            "window_12": summarize_secure_base("trust_window", seeds=seeds, window_k=12, **kw),
            "dual_window": summarize_secure_base("trust_dual_window", seeds=seeds, window_k=12, **kw),
        }
    return out


def discount_trust_comparison(seeds=range(40)) -> dict:
    """Fixed windows K4/K12 vs discounted-Beta trust gamma=.90/.95 across cases."""
    cases = {
        "reliable_mid": dict(p_care=0.85, p_threat=0.08),
        "reliable_high": dict(p_care=0.85, p_threat=0.15),
        "unreliable_mid": dict(p_care=0.15, p_threat=0.08),
        "down_85_to_15": dict(p_care=0.85, switch_to=0.15, p_threat=0.08),
        "up_15_to_85": dict(p_care=0.15, switch_to=0.85, p_threat=0.08),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "window_4": summarize_secure_base("trust_window", seeds=seeds, window_k=4, **kw),
            "window_12": summarize_secure_base("trust_window", seeds=seeds, window_k=12, **kw),
            "discount_90": summarize_secure_base("trust_discount", seeds=seeds, trust_discount=0.90, **kw),
            "discount_95": summarize_secure_base("trust_discount", seeds=seeds, trust_discount=0.95, **kw),
        }
    return out
