"""Stage II candidate toy: fatigue/satiety x safety-gated exploration integration.

Isolated sandbox only; NOT wired to live P2 / no LLM. Three actions:
rest (energy recovery, fear decay), safe exploration (low novelty/cost),
risky exploration (higher novelty, possible harm -> energy loss + fear).
Policies compare always-risky, fatigue-only, safety-only, integrated triple gate.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import statistics


@dataclass
class SafetyExplState:
    energy: float
    curiosity: float
    fear: float
    low_energy_steps: int = 0
    crashes: int = 0
    high_fear_steps: int = 0
    harms: int = 0
    rests: int = 0
    safe_explores: int = 0
    risky_explores: int = 0
    novelty_total: float = 0.0
    unmet_integral: float = 0.0
    caution: float = 0.0
    late_low_energy_steps: int = 0
    late_high_fear_steps: int = 0
    late_harms: int = 0
    late_risky_explores: int = 0
    late_safe_explores: int = 0
    late_novelty_total: float = 0.0


def simulate_safety_exploration(policy: str = "integrated", seed: int = 0,
                                steps: int = 400, *, p_harm: float = 0.45,
                                p_harm_after: float | None = None,
                                switch_step: int = 200,
                                drift_e: float = 0.018, drift_c: float = 0.025,
                                drift_f: float = 0.012, rest_e: float = 0.12,
                                rest_f: float = 0.035, safe_e: float = 0.045,
                                risky_e: float = 0.13, cur_thr: float = 0.35,
                                energy_thr: float = 0.35, fear_thr: float = 0.55,
                                low_energy_thr: float = 0.20,
                                crash_thr: float = 0.02, high_fear_thr: float = 0.70,
                                caution_safe_decay: float = 0.003,
                                caution_decay_base: float = 0.001,
                                caution_decay_growth: float = 0.00004,
                                caution_decay_max: float = 0.006,
                                safe_novelty: float = 0.12,
                                safe_novelty_after: float | None = None,
                                safe_value_threshold: float = 0.06,
                                mix_period: int = 3,
                                mix_curiosity_threshold: float = 0.85) -> SafetyExplState:
    rng = random.Random(int(seed))
    s = SafetyExplState(energy=rng.uniform(0.35, 0.85), curiosity=rng.uniform(0.4, 0.95),
                        fear=rng.uniform(0.05, 0.4))
    caution = 0.0
    since_harm = 0
    safe_value_ema = 0.12
    for step in range(int(steps)):
        cur_p_harm = (p_harm if p_harm_after is None or step < switch_step else p_harm_after)
        cur_safe_novelty = (safe_novelty if safe_novelty_after is None or step < switch_step
                            else safe_novelty_after)
        nov_before = s.novelty_total
        s.energy = max(0.0, min(1.0, s.energy - drift_e + rng.uniform(-0.005, 0.005)))
        s.curiosity = max(0.0, min(1.0, s.curiosity + drift_c + rng.uniform(-0.01, 0.01)))
        s.fear = max(0.0, min(1.0, s.fear + drift_f + rng.uniform(-0.005, 0.005)))
        if s.energy < 0.12:
            action = "rest"
        elif policy == "always_risky":
            action = "risky" if s.curiosity > cur_thr else "rest"
        elif policy == "fatigue_only":
            action = ("risky" if (s.energy > energy_thr and s.curiosity > cur_thr)
                      else ("safe" if s.energy > 0.22 and s.curiosity > cur_thr else "rest"))
        elif policy == "safety_only":
            action = ("risky" if (s.fear < fear_thr and s.curiosity > cur_thr)
                      else ("safe" if s.energy > 0.22 and s.curiosity > cur_thr else "rest"))
        elif policy == "integrated":
            action = ("risky" if (s.energy > energy_thr and s.fear < fear_thr and s.curiosity > cur_thr)
                      else ("safe" if s.energy > 0.22 and s.curiosity > cur_thr else "rest"))
        elif policy in ("adaptive_gate", "adaptive_gate_recover", "adaptive_gate_recover_growing"):
            action = ("risky" if (s.energy > energy_thr and s.fear + caution < fear_thr and s.curiosity > cur_thr)
                      else ("safe" if s.energy > 0.22 and s.curiosity > cur_thr else "rest"))
        elif policy == "adaptive_gate_value_aware":
            if s.energy > energy_thr and s.fear + caution < fear_thr and s.curiosity > cur_thr:
                action = "risky"
            elif s.energy > 0.22 and s.curiosity > cur_thr and safe_value_ema >= safe_value_threshold:
                action = "safe"
            else:
                action = "rest"
        elif policy == "adaptive_gate_value_aware_mix":
            if s.energy > energy_thr and s.fear + caution < fear_thr and s.curiosity > cur_thr:
                action = "risky"
            elif s.energy > 0.22 and s.curiosity > cur_thr:
                if safe_value_ema >= safe_value_threshold or step % max(1, int(mix_period)) == 0 or s.curiosity > mix_curiosity_threshold:
                    action = "safe"
                else:
                    action = "rest"
            else:
                action = "rest"
        elif policy == "adaptive_gate_value_aware_need":
            if s.energy > energy_thr and s.fear + caution < fear_thr and s.curiosity > cur_thr:
                action = "risky"
            elif s.energy > 0.22 and s.curiosity > cur_thr:
                if safe_value_ema >= safe_value_threshold or s.curiosity > mix_curiosity_threshold:
                    action = "safe"
                else:
                    action = "rest"
            else:
                action = "rest"
        else:
            raise ValueError(f"unknown policy: {policy}")
        if action == "rest":
            s.energy = min(1.0, s.energy + rest_e)
            s.fear = max(0.0, s.fear - rest_f)
            s.curiosity = min(1.0, s.curiosity + 0.01)
            s.rests += 1
            if policy in ("adaptive_gate_recover", "adaptive_gate_value_aware", "adaptive_gate_value_aware_mix", "adaptive_gate_value_aware_need"):
                caution = max(0.0, caution - caution_safe_decay)
            elif policy == "adaptive_gate_recover_growing":
                eff = min(caution_decay_max, caution_decay_base + caution_decay_growth * since_harm)
                caution = max(0.0, caution - eff)
                since_harm += 1
        elif action == "safe":
            s.energy = max(0.0, s.energy - safe_e)
            s.curiosity = max(0.0, s.curiosity - 0.09)
            s.fear = max(0.0, s.fear - 0.01)
            s.safe_explores += 1
            s.novelty_total += cur_safe_novelty
            if policy in ("adaptive_gate_recover", "adaptive_gate_value_aware", "adaptive_gate_value_aware_mix", "adaptive_gate_value_aware_need"):
                caution = max(0.0, caution - caution_safe_decay)
            elif policy == "adaptive_gate_recover_growing":
                eff = min(caution_decay_max, caution_decay_base + caution_decay_growth * since_harm)
                caution = max(0.0, caution - eff)
                since_harm += 1
            if policy in ("adaptive_gate_value_aware", "adaptive_gate_value_aware_mix", "adaptive_gate_value_aware_need"):
                safe_value_ema = 0.8 * safe_value_ema + 0.2 * cur_safe_novelty
        else:
            s.energy = max(0.0, s.energy - risky_e)
            s.curiosity = max(0.0, s.curiosity - 0.22)
            s.fear = max(0.0, s.fear - 0.01)
            s.risky_explores += 1
            harm = rng.random() < cur_p_harm
            if harm:
                s.energy = max(0.0, s.energy - 0.08)
                s.fear = min(1.0, s.fear + 0.32)
                s.harms += 1
                s.novelty_total += 0.15
                if policy in ("adaptive_gate", "adaptive_gate_recover", "adaptive_gate_recover_growing", "adaptive_gate_value_aware", "adaptive_gate_value_aware_mix", "adaptive_gate_value_aware_need"):
                    caution = min(0.5, caution + 0.15)
                    if policy == "adaptive_gate_recover_growing":
                        since_harm = 0
            else:
                s.novelty_total += 0.35
                if policy in ("adaptive_gate", "adaptive_gate_recover", "adaptive_gate_recover_growing", "adaptive_gate_value_aware", "adaptive_gate_value_aware_mix", "adaptive_gate_value_aware_need"):
                    caution = max(0.0, caution - 0.02)
                    if policy == "adaptive_gate_recover_growing":
                        since_harm += 1
        s.low_energy_steps += int(s.energy <= low_energy_thr)
        s.crashes += int(s.energy <= crash_thr)
        s.high_fear_steps += int(s.fear >= high_fear_thr)
        s.unmet_integral += max(0.0, s.curiosity - 0.75) + max(0.0, s.fear - 0.60)
        s.caution = caution
        if step >= int(switch_step):
            s.late_low_energy_steps += int(s.energy <= low_energy_thr)
            s.late_high_fear_steps += int(s.fear >= high_fear_thr)
            s.late_harms += int(action == "risky" and harm)
            s.late_risky_explores += int(action == "risky")
            s.late_safe_explores += int(action == "safe")
            s.late_novelty_total += s.novelty_total - nov_before
    return s


def summarize_safety_exploration(policy: str = "integrated", seeds=range(40), **kwargs) -> dict:
    runs = [simulate_safety_exploration(policy, seed=s, **kwargs) for s in seeds]
    return {"policy": policy, "n_seeds": len(runs),
            "mean_energy": statistics.fmean(r.energy for r in runs),
            "mean_curiosity": statistics.fmean(r.curiosity for r in runs),
            "mean_fear": statistics.fmean(r.fear for r in runs),
            "mean_low_energy_steps": statistics.fmean(r.low_energy_steps for r in runs),
            "total_crashes": sum(r.crashes for r in runs),
            "mean_high_fear_steps": statistics.fmean(r.high_fear_steps for r in runs),
            "mean_harms": statistics.fmean(r.harms for r in runs),
            "mean_risky_explores": statistics.fmean(r.risky_explores for r in runs),
            "mean_safe_explores": statistics.fmean(r.safe_explores for r in runs),
            "mean_rests": statistics.fmean(r.rests for r in runs),
            "mean_novelty_total": statistics.fmean(r.novelty_total for r in runs),
            "mean_unmet_integral": statistics.fmean(r.unmet_integral for r in runs),
            "mean_caution": statistics.fmean(r.caution for r in runs),
            "mean_late_low_energy_steps": statistics.fmean(r.late_low_energy_steps for r in runs),
            "mean_late_high_fear_steps": statistics.fmean(r.late_high_fear_steps for r in runs),
            "mean_late_harms": statistics.fmean(r.late_harms for r in runs),
            "mean_late_risky_explores": statistics.fmean(r.late_risky_explores for r in runs),
            "mean_late_safe_explores": statistics.fmean(r.late_safe_explores for r in runs),
            "mean_late_novelty_total": statistics.fmean(r.late_novelty_total for r in runs)}


def integrated_threshold_sweep(seeds=range(1000, 1050), p_harm: float = 0.45,
                               energy_thresholds=(0.25, 0.35, 0.45),
                               fear_thresholds=(0.40, 0.55, 0.70)) -> dict:
    """Cross energy/fear gate thresholds for the integrated toy policy."""
    out = {}
    for et in energy_thresholds:
        for ft in fear_thresholds:
            out[(float(et), float(ft))] = summarize_safety_exploration(
                "integrated", seeds=seeds, p_harm=p_harm,
                energy_thr=float(et), fear_thr=float(ft))
    return out


def adaptive_caution_comparison(seeds=range(40)) -> dict:
    """Fixed triple gate vs harm-driven adaptive caution gate across danger levels."""
    out = {}
    for ph in (0.20, 0.45, 0.70):
        out[str(ph)] = {
            "integrated": summarize_safety_exploration("integrated", seeds=seeds, p_harm=ph),
            "adaptive_gate": summarize_safety_exploration("adaptive_gate", seeds=seeds, p_harm=ph),
        }
    return out


def danger_switch_comparison(seeds=range(40)) -> dict:
    """High->low danger and low->high switches for fixed vs adaptive caution gate."""
    cases = {
        "high_to_low": dict(p_harm=0.70, p_harm_after=0.20),
        "low_to_high": dict(p_harm=0.20, p_harm_after=0.70),
        "stable_low": dict(p_harm=0.20, p_harm_after=0.20),
        "stable_high": dict(p_harm=0.70, p_harm_after=0.70),
    }
    return {case: {p: summarize_safety_exploration(p, seeds=seeds, **kw)
                   for p in ("integrated", "adaptive_gate")}
            for case, kw in cases.items()}


def caution_recovery_comparison(seeds=range(40), safe_decay: float = 0.003) -> dict:
    """Fixed, harm-only adaptive, and safe-period-decay recovery caution policies."""
    cases = {
        "stable_low": dict(p_harm=0.20, p_harm_after=0.20),
        "stable_mid": dict(p_harm=0.45, p_harm_after=0.45),
        "stable_high": dict(p_harm=0.70, p_harm_after=0.70),
        "high_to_low": dict(p_harm=0.70, p_harm_after=0.20),
        "low_to_high": dict(p_harm=0.20, p_harm_after=0.70),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "integrated": summarize_safety_exploration("integrated", seeds=seeds, **kw),
            "adaptive_gate": summarize_safety_exploration("adaptive_gate", seeds=seeds, **kw),
            "adaptive_recover": summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds, caution_safe_decay=safe_decay, **kw),
        }
    return out


def caution_decay_sweep(decays=(0.0, 0.001, 0.002, 0.003, 0.005, 0.01),
                        seeds=range(1000, 1100)) -> dict:
    """Tradeoff curve of safe-period caution decay under stable/switching danger."""
    cases = {
        "stable_low": dict(p_harm=0.20, p_harm_after=0.20),
        "stable_high": dict(p_harm=0.70, p_harm_after=0.70),
        "high_to_low": dict(p_harm=0.70, p_harm_after=0.20),
        "low_to_high": dict(p_harm=0.20, p_harm_after=0.70),
    }
    out = {}
    for dec in decays:
        out[float(dec)] = {
            case: summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds,
                caution_safe_decay=float(dec), **kw)
            for case, kw in cases.items()
        }
    return out


def growing_caution_comparison(seeds=range(40)) -> dict:
    """Compare fixed, no-decay adaptive, fixed .003, and time-since-harm growing decay."""
    cases = {
        "stable_low": dict(p_harm=0.20, p_harm_after=0.20),
        "stable_mid": dict(p_harm=0.45, p_harm_after=0.45),
        "stable_high": dict(p_harm=0.70, p_harm_after=0.70),
        "high_to_low": dict(p_harm=0.70, p_harm_after=0.20),
        "low_to_high": dict(p_harm=0.20, p_harm_after=0.70),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "integrated": summarize_safety_exploration("integrated", seeds=seeds, **kw),
            "adaptive_gate": summarize_safety_exploration("adaptive_gate", seeds=seeds, **kw),
            "recover_003": summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds, caution_safe_decay=0.003, **kw),
            "growing_A": summarize_safety_exploration(
                "adaptive_gate_recover_growing", seeds=seeds, caution_decay_base=0.001,
                caution_decay_growth=0.00004, caution_decay_max=0.006, **kw),
            "growing_B": summarize_safety_exploration(
                "adaptive_gate_recover_growing", seeds=seeds, caution_decay_base=0.0005,
                caution_decay_growth=0.00005, caution_decay_max=0.008, **kw),
        }
    return out


def safe_value_comparison(seeds=range(40), safe_novelties=(0.02, 0.06, 0.12, 0.30)) -> dict:
    """Value of safe exploration boundary at p_harm=.45 for fixed/adaptive/recover policies."""
    out = {}
    for sn in safe_novelties:
        out[float(sn)] = {
            "integrated": summarize_safety_exploration(
                "integrated", seeds=seeds, p_harm=0.45, safe_novelty=float(sn)),
            "adaptive_gate": summarize_safety_exploration(
                "adaptive_gate", seeds=seeds, p_harm=0.45, safe_novelty=float(sn)),
            "adaptive_recover": summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds, p_harm=0.45, safe_novelty=float(sn),
                caution_safe_decay=0.003),
            "adaptive_value_aware": summarize_safety_exploration(
                "adaptive_gate_value_aware", seeds=seeds, p_harm=0.45, safe_novelty=float(sn),
                caution_safe_decay=0.003, safe_value_threshold=0.06),
            "adaptive_value_mix": summarize_safety_exploration(
                "adaptive_gate_value_aware_mix", seeds=seeds, p_harm=0.45, safe_novelty=float(sn),
                caution_safe_decay=0.003, safe_value_threshold=0.06),
        }
    return out


def safe_value_switch_comparison(seeds=range(40)) -> dict:
    """Safe-alt value reversals (.02<->.30) under fixed p_harm .45 for value-aware policies."""
    cases = {
        "stable_low": dict(safe_novelty=0.02, safe_novelty_after=0.02),
        "stable_high": dict(safe_novelty=0.30, safe_novelty_after=0.30),
        "low_to_high": dict(safe_novelty=0.02, safe_novelty_after=0.30),
        "high_to_low": dict(safe_novelty=0.30, safe_novelty_after=0.02),
    }
    out = {}
    for case, kw in cases.items():
        out[case] = {
            "integrated": summarize_safety_exploration("integrated", seeds=seeds, p_harm=0.45, **kw),
            "adaptive_recover": summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds, p_harm=0.45, caution_safe_decay=0.003, **kw),
            "adaptive_value_aware": summarize_safety_exploration(
                "adaptive_gate_value_aware", seeds=seeds, p_harm=0.45, caution_safe_decay=0.003,
                safe_value_threshold=0.06, **kw),
            "adaptive_value_mix": summarize_safety_exploration(
                "adaptive_gate_value_aware_mix", seeds=seeds, p_harm=0.45, caution_safe_decay=0.003,
                safe_value_threshold=0.06, **kw),
        }
    return out


def value_aware_danger_robustness(seeds=range(40), safe_novelty: float = 0.02) -> dict:
    """Value-aware policies at low/high harm probability with low-value safe alternative."""
    out = {}
    for ph in (0.20, 0.70):
        out[str(ph)] = {
            "integrated": summarize_safety_exploration(
                "integrated", seeds=seeds, p_harm=ph, safe_novelty=safe_novelty),
            "adaptive_recover": summarize_safety_exploration(
                "adaptive_gate_recover", seeds=seeds, p_harm=ph, safe_novelty=safe_novelty,
                caution_safe_decay=0.003),
            "adaptive_value_aware": summarize_safety_exploration(
                "adaptive_gate_value_aware", seeds=seeds, p_harm=ph, safe_novelty=safe_novelty,
                caution_safe_decay=0.003, safe_value_threshold=0.06),
            "adaptive_value_mix": summarize_safety_exploration(
                "adaptive_gate_value_aware_mix", seeds=seeds, p_harm=ph, safe_novelty=safe_novelty,
                caution_safe_decay=0.003, safe_value_threshold=0.06),
        }
    return out


def mix_probe_sweep(seeds=range(40), periods=(1, 2, 3, 4, 5, 8),
                    curiosity_thresholds=(0.78, 0.82, 0.85, 0.90, 0.95)) -> dict:
    """Probe-period and curiosity-threshold sensitivity for mix at low safe value."""
    base = dict(p_harm=0.45, safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    out = {"periods": {}, "curiosity_thresholds": {}}
    for per in periods:
        out["periods"][int(per)] = summarize_safety_exploration(
            "adaptive_gate_value_aware_mix", seeds=seeds, mix_period=int(per),
            mix_curiosity_threshold=0.85, **base)
    for ct in curiosity_thresholds:
        out["curiosity_thresholds"][float(ct)] = summarize_safety_exploration(
            "adaptive_gate_value_aware_mix", seeds=seeds, mix_period=3,
            mix_curiosity_threshold=float(ct), **base)
    return out


def mix_need_probe_sweep(seeds=range(40), periods=(5, 8),
                         curiosity_thresholds=(0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.95)) -> dict:
    """Curiosity-triggered safe probing at longer periods (where it can become active)."""
    base = dict(p_harm=0.45, safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    out = {}
    for per in periods:
        out[str(per)] = {
            str(float(ct)): summarize_safety_exploration(
                "adaptive_gate_value_aware_mix", seeds=seeds, mix_period=int(per),
                mix_curiosity_threshold=float(ct), **base)
            for ct in curiosity_thresholds
        }
    return out


def pure_curiosity_probe_sweep(seeds=range(40),
                               thresholds=(0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75)) -> dict:
    """Pure curiosity-triggered safe probing (no periodic timer) at low safe value."""
    base = dict(p_harm=0.45, safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
    out = {
        "thresholds": {
            float(ct): summarize_safety_exploration(
                "adaptive_gate_value_aware_need", seeds=seeds, mix_curiosity_threshold=float(ct), **base)
            for ct in thresholds
        },
        "recover": summarize_safety_exploration(
            "adaptive_gate_recover", seeds=seeds, p_harm=0.45, safe_novelty=0.02, caution_safe_decay=0.003),
        "mix_period3": summarize_safety_exploration(
            "adaptive_gate_value_aware_mix", seeds=seeds, mix_period=3,
            mix_curiosity_threshold=0.85, **base),
    }
    return out


def pure_curiosity_boundary_comparison(seeds=range(40)) -> dict:
    """Pure curiosity-triggered policy at low/high danger and safe-value reversals."""
    base = dict(caution_safe_decay=0.003, safe_value_threshold=0.06)
    out = {"danger": {}, "switch": {}}
    for ph in (0.20, 0.70):
        kw = dict(p_harm=ph, safe_novelty=0.02)
        out["danger"][str(ph)] = {
            "recover": summarize_safety_exploration("adaptive_gate_recover", seeds=seeds,
                                                    p_harm=ph, safe_novelty=0.02, caution_safe_decay=0.003),
            "mix_period3": summarize_safety_exploration("adaptive_gate_value_aware_mix", seeds=seeds,
                                                        p_harm=ph, safe_novelty=0.02, mix_period=3,
                                                        mix_curiosity_threshold=0.85, **base),
            "pure_ct04": summarize_safety_exploration("adaptive_gate_value_aware_need", seeds=seeds,
                                                      mix_curiosity_threshold=0.40, **kw, **base),
            "pure_ct075": summarize_safety_exploration("adaptive_gate_value_aware_need", seeds=seeds,
                                                       mix_curiosity_threshold=0.75, **kw, **base),
        }
    for case, sn0, sn1 in (("low_to_high", 0.02, 0.30), ("high_to_low", 0.30, 0.02)):
        kw = dict(p_harm=0.45, safe_novelty=sn0, safe_novelty_after=sn1, switch_step=200)
        out["switch"][case] = {
            "recover": summarize_safety_exploration("adaptive_gate_recover", seeds=seeds,
                                                    p_harm=0.45, safe_novelty=sn0, safe_novelty_after=sn1,
                                                    switch_step=200, caution_safe_decay=0.003),
            "valueaware": summarize_safety_exploration("adaptive_gate_value_aware", seeds=seeds,
                                                       **kw, **base),
            "mix_period3": summarize_safety_exploration("adaptive_gate_value_aware_mix", seeds=seeds,
                                                        mix_period=3, mix_curiosity_threshold=0.85, **kw, **base),
            "pure_ct04": summarize_safety_exploration("adaptive_gate_value_aware_need", seeds=seeds,
                                                      mix_curiosity_threshold=0.40, **kw, **base),
            "pure_ct075": summarize_safety_exploration("adaptive_gate_value_aware_need", seeds=seeds,
                                                       mix_curiosity_threshold=0.75, **kw, **base),
        }
    return out
