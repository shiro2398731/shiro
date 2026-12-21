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
import random


@dataclass(frozen=True)
class BodyState:
    energy: float
    fear: float
    curiosity: float
    caution: float = 0.0
    tension: float = 0.0
    care_available: float = 0.0


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def drive_profile(state: BodyState) -> dict:
    """Continuous pressures derived only from body state; all in [0,1]."""
    e, c = _clamp01(state.energy), _clamp01(state.curiosity)
    fc = _clamp01(state.fear + state.caution)
    can_act = _clamp01((e - 0.22) / 0.78)
    curiosity_pressure = _clamp01((c - 0.35) / 0.65)
    tension = _clamp01(state.tension)
    care = _clamp01(state.care_available)
    return {
        "rest_pressure": _clamp01((0.35 - e) / 0.35),
        "safety_pressure": fc,
        "curiosity_pressure": curiosity_pressure,
        "tension_pressure": tension,
        "explore_pressure": curiosity_pressure * can_act * _clamp01((1.0 - fc) / 0.45),
        "safe_probe_pressure": curiosity_pressure * can_act * _clamp01((fc - 0.35) / 0.55),
        "soothe_pressure": _clamp01((tension - 0.35) / 0.65) * can_act,
        "care_seeking_pressure": care * can_act * max(_clamp01((fc - 0.25) / 0.75),
                                                       _clamp01((tension - 0.25) / 0.75)),
    }


def state_to_action(state: BodyState, utterance: str | None = None,
                    care_mode: str = "distress_first") -> str:
    """Choose a nonverbal action code from body state; utterance is ignored by design."""
    _ = utterance  # intentionally not an input to the decision
    e, c = _clamp01(state.energy), _clamp01(state.curiosity)
    fc = _clamp01(state.fear + state.caution)
    if e <= 0.12:
        return "rest_collapsed"
    if e <= 0.35:
        return "rest"
    care = _clamp01(state.care_available)
    tension_high = _clamp01(state.tension) >= 0.65
    if care_mode == "distress_first" and care >= 0.5 and (fc >= 0.45 or tension_high):
        return "seek_care"
    if fc >= 0.45:
        if e > 0.22 and c > 0.35:
            return "safe_probe"
        return "avoid"
    if care_mode == "tension_only_after_safety" and care >= 0.5 and tension_high:
        return "seek_care"
    if tension_high:
        return "soothe"
    if c > 0.35:
        return "explore"
    return "rest"


def trace_actions(states, utterance: str | None = None) -> list[str]:
    return [state_to_action(s, utterance) for s in states]


def simulate_grounded_loop(seed: int = 0, steps: int = 400, p_harm: float = 0.45,
                           safe_novelty: float = 0.12, utterance: str | None = None,
                           initial_energy: float = 0.80, initial_fear: float = 0.10,
                           initial_curiosity: float = 0.60, initial_caution: float = 0.0,
                           initial_tension: float = 0.0, initial_care_available: float = 0.0,
                           care_mode: str = "distress_first", severe_fc_threshold: float = 0.60,
                           severe_tension_threshold: float = 0.85, severe_soft_gain: float = 2.0,
                           severe_soft_min_ratio: float = 0.35, rest_energy_gain: float = 0.12,
                           care_min_energy: float = 0.35, post_care_protect_steps: int = 0,
                           post_harm_protect_steps: int = 0, fatigue_guard_energy: float = 0.0,
                           severe_fear_boost: float = 0.0, severe_soft_escalation: float = 0.0) -> dict:
    """Closed-loop toy: body scalars -> state_to_action -> body updates (utterance ignored).

    Constructed sandbox only: no live P2, no learning, no LLM. The return includes the
    action trace and harm-step indices so tests can inspect post-harm action shifts.
    """
    rng = random.Random(seed)
    care_rng = random.Random((seed << 1) ^ 0x5EED)
    e = _clamp01(initial_energy)
    f = _clamp01(initial_fear)
    c = _clamp01(initial_curiosity)
    caution = _clamp01(initial_caution)
    tension = _clamp01(initial_tension)
    care = _clamp01(initial_care_available)
    actions: list[str] = []
    harm_steps: list[int] = []
    novelty = harms = rests = collapsed = avoids = explores = safe_probes = soothes = cares = 0
    low_e = crashes = high_f = 0
    unmet = 0.0
    last_action = None
    protect_left = 0
    harm_protect_left = 0
    care_miss_streak = 0
    for t in range(steps):
        c = min(1.0, c + 0.025)
        tension = min(1.0, tension + 0.006)
        if care_mode == "graded_probability":
            distressed = (f + caution >= 0.45) or (tension >= 0.65)
            if e > 0.35 and distressed and care > 0.0 and care_rng.random() < care:
                action = "seek_care"
            else:
                action = state_to_action(BodyState(e, f, c, caution, tension, 0.0), utterance, "distress_first")
        elif care_mode == "severe_graded":
            severe = (f + caution >= severe_fc_threshold) or (tension >= severe_tension_threshold)
            if e > care_min_energy and severe and care > 0.0 and care_rng.random() < care:
                action = "seek_care"
            else:
                action = state_to_action(BodyState(e, f, c, caution, tension, 0.0), utterance, "distress_first")
        elif care_mode == "severe_graded_soft":
            ex_fc = (f + caution - severe_fc_threshold) / max(1e-9, 1.0 - severe_fc_threshold)
            ex_t = (tension - severe_tension_threshold) / max(1e-9, 1.0 - severe_tension_threshold)
            excess = max(0.0, ex_fc, ex_t)
            fear_excess = _clamp01((f - 0.70) / 0.20)
            effective_gain = (severe_soft_gain * (1.0 + severe_fear_boost * fear_excess)
                              * (1.0 + severe_soft_escalation * min(care_miss_streak, 8)))
            p_care = care * min(1.0, excess * effective_gain)
            if e > care_min_energy and p_care > 0.0 and care_rng.random() < p_care:
                action = "seek_care"
                care_miss_streak = 0
            else:
                action = state_to_action(BodyState(e, f, c, caution, tension, 0.0), utterance, "distress_first")
                if care > 0.0 and excess > 0.0:
                    care_miss_streak += 1
                else:
                    care_miss_streak = 0
        elif care_mode == "severe_graded_soft_energy":
            ex_fc = (f + caution - severe_fc_threshold) / max(1e-9, 1.0 - severe_fc_threshold)
            ex_t = (tension - severe_tension_threshold) / max(1e-9, 1.0 - severe_tension_threshold)
            excess = max(0.0, ex_fc, ex_t)
            energy_scale = min(1.0, max(severe_soft_min_ratio, (e - 0.35) / 0.45))
            p_care = care * min(1.0, excess * severe_soft_gain * energy_scale)
            if e > care_min_energy and p_care > 0.0 and care_rng.random() < p_care:
                action = "seek_care"
            else:
                action = state_to_action(BodyState(e, f, c, caution, tension, 0.0), utterance, "distress_first")
        elif care_mode == "care_alternate_safe_probe":
            fc_now = _clamp01(f + caution)
            if e > 0.35 and care >= 0.5 and (fc_now >= 0.45 or tension >= 0.65):
                if last_action == "seek_care" and fc_now >= 0.45 and c > 0.35:
                    action = "safe_probe"
                else:
                    action = "seek_care"
            else:
                action = state_to_action(BodyState(e, f, c, caution, tension, 0.0), utterance, "distress_first")
        else:
            action = state_to_action(BodyState(e, f, c, caution, tension, care), utterance, care_mode)
        if (protect_left > 0 or harm_protect_left > 0) and action == "explore":
            action = "safe_probe"
        if action == "explore" and e <= fatigue_guard_energy:
            action = "rest"
        if action == "seek_care":
            protect_left = max(0, int(post_care_protect_steps))
        elif protect_left > 0:
            protect_left -= 1
        if harm_protect_left > 0:
            harm_protect_left -= 1
        actions.append(action)
        if action in ("rest", "rest_collapsed"):
            rests += 1
            collapsed += int(action == "rest_collapsed")
            e = min(1.0, e + rest_energy_gain)
            f = max(0.0, f - 0.03)
            c = min(1.0, c + 0.01)
            caution = max(0.0, caution - 0.003)
            tension = max(0.0, tension - 0.02)
        elif action == "avoid":
            avoids += 1
            e = min(1.0, e + 0.02)
            f = max(0.0, f - 0.02)
            c = min(1.0, c + 0.01)
            caution = max(0.0, caution - 0.002)
            tension = max(0.0, tension - 0.005)
        elif action == "soothe":
            soothes += 1
            e = max(0.0, e - 0.02)
            f = max(0.0, f - 0.015)
            caution = max(0.0, caution - 0.002)
            tension = max(0.0, tension - 0.35)
        elif action == "seek_care":
            cares += 1
            e = min(1.0, e + 0.01)
            f = max(0.0, f - 0.12)
            caution = max(0.0, caution - 0.01)
            tension = max(0.0, tension - 0.15)
        elif action == "safe_probe":
            safe_probes += 1
            e = max(0.0, e - 0.045)
            c = max(0.0, c - 0.09)
            f = max(0.0, f - 0.01)
            caution = max(0.0, caution - 0.003)
            tension = max(0.0, tension - 0.01)
            novelty += safe_novelty
        else:  # explore (risky)
            explores += 1
            e = max(0.0, e - 0.06)
            c = max(0.0, c - 0.22)
            f = max(0.0, f - 0.01)
            tension = max(0.0, tension - 0.02)
            if rng.random() < p_harm:
                harms += 1
                harm_steps.append(t)
                e = max(0.0, e - 0.08)
                f = min(1.0, f + 0.32)
                caution = min(0.5, caution + 0.15)
                tension = min(1.0, tension + 0.15)
                novelty += 0.15
                harm_protect_left = max(0, int(post_harm_protect_steps))
            else:
                caution = max(0.0, caution - 0.02)
                novelty += 0.35
        low_e += int(e <= 0.12)
        crashes += int(e <= 0.0)
        high_f += int(f >= 0.60)
        unmet += max(0.0, c - 0.75) + max(0.0, f - 0.60)
        last_action = action
    return {"seed": seed, "steps": steps, "novelty": novelty, "harms": harms,
            "low_energy_steps": low_e, "crashes": crashes, "high_fear_steps": high_f,
            "unmet_integral": unmet, "rests": rests, "collapsed": collapsed,
            "avoids": avoids, "explores": explores, "safe_probes": safe_probes,
            "soothes": soothes, "cares": cares, "final_caution": caution, "final_tension": tension,
            "actions": actions, "harm_steps": harm_steps}


def summarize_grounded_loop(seeds=range(40), **kwargs) -> dict:
    runs = [simulate_grounded_loop(seed=s, **kwargs) for s in seeds]
    out = {"runs": len(runs), "total_crashes": sum(r["crashes"] for r in runs),
           "total_harms": sum(r["harms"] for r in runs), "total_novelty": sum(r["novelty"] for r in runs)}
    for key, out_key in (("novelty", "mean_novelty"), ("harms", "mean_harms"),
                         ("low_energy_steps", "mean_low_energy_steps"), ("high_fear_steps", "mean_high_fear_steps"),
                         ("unmet_integral", "mean_unmet"), ("rests", "mean_rests"),
                         ("collapsed", "mean_collapsed"), ("avoids", "mean_avoids"),
                         ("explores", "mean_explores"), ("safe_probes", "mean_safe_probes"),
                         ("soothes", "mean_soothes"), ("final_caution", "mean_final_caution"),
                         ("final_tension", "mean_final_tension"), ("cares", "mean_cares")):
        out[out_key] = sum(r[key] for r in runs) / len(runs)
    return out


def grounded_loop_danger_sweep(seeds=range(1000, 1100), p_harms=(0.20, 0.45, 0.70)) -> dict:
    """Danger-level sweep for the constructed closed-loop proxy (100 fresh seeds optional)."""
    return {str(float(ph)): summarize_grounded_loop(seeds=seeds, p_harm=float(ph)) for ph in p_harms}


def grounded_intervention_comparison(seeds=range(40)) -> dict:
    """Initial body-state interventions (no words) and seed-0 short action traces."""
    cases = {
        "default": {},
        "low_energy_020": {"initial_energy": 0.20},
        "very_low_energy_008": {"initial_energy": 0.08},
        "high_fear_070": {"initial_fear": 0.70},
        "high_caution_050": {"initial_caution": 0.50},
        "low_curiosity_010": {"initial_curiosity": 0.10},
        "high_tension_085": {"initial_tension": 0.85},
        "high_fear_070_with_care_080": {"initial_fear": 0.70, "initial_care_available": 0.80},
    }
    out = {}
    for name, kw in cases.items():
        summary = summarize_grounded_loop(seeds=seeds, **kw)
        summary["seed0_first10"] = simulate_grounded_loop(seed=0, steps=10, **kw)["actions"]
        out[name] = summary
    return out


def care_availability_cliff_comparison(seeds=range(40),
                                       care_levels=(0.0, 0.40, 0.49, 0.50, 0.60, 0.80, 1.0)) -> dict:
    """Threshold-discontinuity check for care_available (toy policy uses a hard >=.5 gate)."""
    out = {}
    for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70})):
        out[label] = {}
        for mode in ("distress_first", "tension_only_after_safety"):
            out[label][mode] = {
                float(ca): summarize_grounded_loop(seeds=seeds, initial_care_available=float(ca),
                                                    care_mode=mode, **base)
                for ca in care_levels
            }
    return out


def graded_care_comparison(seeds=range(40),
                           care_levels=(0.0, 0.20, 0.40, 0.50, 0.60, 0.80, 1.0)) -> dict:
    """Probabilistic graded care access (care_mode='graded_probability') sweep."""
    out = {}
    for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70})):
        out[label] = {
            float(ca): summarize_grounded_loop(seeds=seeds, initial_care_available=float(ca),
                                                care_mode="graded_probability", **base)
            for ca in care_levels
        }
    return out


def graded_care_danger_sweep(seeds=range(40), p_harms=(0.20, 0.45, 0.70),
                             care_levels=(0.0, 0.20, 0.40, 0.60, 0.80, 1.0)) -> dict:
    """Graded-probability care across danger levels (default start)."""
    return {
        str(float(ph)): {
            float(ca): summarize_grounded_loop(seeds=seeds, p_harm=float(ph),
                                                initial_care_available=float(ca),
                                                care_mode="graded_probability")
            for ca in care_levels
        }
        for ph in p_harms
    }


def graded_care_fear_sweep(seeds=range(40), fears=(0.10, 0.30, 0.50, 0.70, 0.90),
                           care_levels=(0.0, 0.60, 0.80)) -> dict:
    """Graded-probability care versus initial fear at mid danger (p_harm=.45)."""
    return {
        float(f): {
            float(ca): summarize_grounded_loop(seeds=seeds, initial_fear=float(f), p_harm=0.45,
                                                initial_care_available=float(ca),
                                                care_mode="graded_probability")
            for ca in care_levels
        }
        for f in fears
    }


def severe_graded_comparison(seeds=range(40)) -> dict:
    """Compare no-care, graded care (.8), and severe-only graded care (.6/.8) at default/F.70/F.90."""
    configs = {
        "nocare": {},
        "graded_08": {"initial_care_available": 0.80, "care_mode": "graded_probability"},
        "severe_06": {"initial_care_available": 0.60, "care_mode": "severe_graded"},
        "severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
    }
    out = {}
    for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70}),
                        ("initial_fear_090", {"initial_fear": 0.90})):
        out[label] = {name: summarize_grounded_loop(seeds=seeds, p_harm=0.45, **base, **kw)
                      for name, kw in configs.items()}
    return out


def severe_graded_danger_sweep(seeds=range(40), p_harms=(0.20, 0.45, 0.70)) -> dict:
    """No-care / graded .8 / severe .6/.8 across danger levels at default and F=.70 starts."""
    return {
        str(float(ph)): {
            "default": {
                name: summarize_grounded_loop(seeds=seeds, p_harm=float(ph), **kw)
                for name, kw in {
                    "nocare": {},
                    "graded_08": {"initial_care_available": 0.80, "care_mode": "graded_probability"},
                    "severe_06": {"initial_care_available": 0.60, "care_mode": "severe_graded"},
                    "severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
                }.items()
            },
            "initial_fear_070": {
                name: summarize_grounded_loop(seeds=seeds, p_harm=float(ph), initial_fear=0.70, **kw)
                for name, kw in {
                    "nocare": {},
                    "graded_08": {"initial_care_available": 0.80, "care_mode": "graded_probability"},
                    "severe_06": {"initial_care_available": 0.60, "care_mode": "severe_graded"},
                    "severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
                }.items()
            },
        }
        for ph in p_harms
    }


def severe_threshold_sweep(seeds=range(40), thresholds=(0.60, 0.65, 0.70, 0.75),
                           tension_threshold: float = 0.85) -> dict:
    """Raising the severe fear+caution gate: less default premium, but relief starts to break near the gate."""
    return {
        float(th): {
            label: summarize_grounded_loop(seeds=seeds, initial_care_available=0.80,
                                            care_mode="severe_graded", severe_fc_threshold=float(th),
                                            severe_tension_threshold=float(tension_threshold), **base)
            for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70}),
                                ("initial_fear_090", {"initial_fear": 0.90}))
        }
        for th in thresholds
    }


def severe_soft_comparison(seeds=range(40)) -> dict:
    """No-care vs hard severe .8 vs soft severe (gain 1/2/3, care .8) at default/F.70/F.90."""
    configs = {
        "nocare": {},
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 1.0},
        "soft_gain2": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 2.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 3.0},
    }
    return {
        label: {name: summarize_grounded_loop(seeds=seeds, p_harm=0.45, **base, **kw)
                for name, kw in configs.items()}
        for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70}),
                            ("initial_fear_090", {"initial_fear": 0.90}))
    }


def severe_soft_danger_sweep(seeds=range(40), p_harms=(0.20, 0.70)) -> dict:
    """Soft severe (gain1/gain3) vs hard severe vs nocare at low/high danger, default and F.70 starts."""
    configs = {
        "nocare": {},
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 1.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0},
    }
    return {
        str(float(ph)): {
            label: {name: summarize_grounded_loop(seeds=seeds, p_harm=float(ph), **base, **kw)
                    for name, kw in configs.items()}
            for label, base in (("default", {}), ("initial_fear_070", {"initial_fear": 0.70}))
        }
        for ph in p_harms
    }


def severe_care_energy_sweep(seeds=range(40), energies=(0.15, 0.30, 0.50, 0.80)) -> dict:
    """Initial energy/fatigue boundary with F=.70: no-care vs hard severe .8 vs soft gain1/gain3."""
    configs = {
        "nocare": {},
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 1.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0},
    }
    return {
        str(float(e)): {name: summarize_grounded_loop(seeds=seeds, initial_energy=float(e), initial_fear=0.70, **kw)
                        for name, kw in configs.items()}
        for e in energies
    }


def severe_care_tension_gate_comparison(seeds=range(40), tension: float = 0.90,
                                        fears=(0.10, 0.40, 0.70)) -> dict:
    """High initial tension with varying fear: does the tension gate hijack soothe or help care?"""
    configs = {
        "nocare": {},
        "hard_gate": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "hard_fear_only": {"initial_care_available": 0.80, "care_mode": "severe_graded",
                           "severe_tension_threshold": 2.0},
        "soft_g3_gate": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 3.0},
        "soft_g3_fear_only": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                              "severe_soft_gain": 3.0, "severe_tension_threshold": 2.0},
    }
    return {
        str(float(f)): {name: summarize_grounded_loop(seeds=seeds, initial_tension=float(tension),
                                                     initial_fear=float(f), **kw)
                        for name, kw in configs.items()}
        for f in fears
    }


def severe_soft_energy_scaling_comparison(seeds=range(40), energies=(0.15, 0.30, 0.50, 0.65, 0.80)) -> dict:
    """Negative/limited prototype: instantaneous energy-scaled soft gain vs static gain1/gain3."""
    configs = {
        "nocare": {},
        "static_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 1.0},
        "static_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 3.0},
        "energy_scaled_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft_energy",
                                "severe_soft_gain": 3.0, "severe_soft_min_ratio": 0.35},
    }
    return {
        str(float(e)): {name: summarize_grounded_loop(seeds=seeds, initial_energy=float(e),
                                                     initial_fear=0.70, **kw)
                        for name, kw in configs.items()}
        for e in energies
    }


def severe_slow_recovery_comparison(seeds=range(40), rest_gains=(0.12, 0.06, 0.03)) -> dict:
    """Does persistent fatigue make energy-scaled soft gain useful, or is care simply not worth it?"""
    configs = {
        "nocare": {},
        "static_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 1.0},
        "static_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 3.0},
        "energy_scaled_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft_energy",
                                "severe_soft_gain": 3.0, "severe_soft_min_ratio": 0.35},
    }
    return {
        str(float(rg)): {name: summarize_grounded_loop(seeds=seeds, initial_energy=0.15, initial_fear=0.70,
                                                      rest_energy_gain=float(rg), **kw)
                         for name, kw in configs.items()}
        for rg in rest_gains
    }


def severe_min_energy_comparison(seeds=range(40), energies=(0.15, 0.50, 0.80),
                                 min_energies=(0.35, 0.50, 0.65, 0.80),
                                 gains=(1.0, 3.0)) -> dict:
    """Negative/limited prototype: requiring higher energy before seeking soft care."""
    return {
        str(float(e)): {
            str(float(g)): {
                str(float(me)): summarize_grounded_loop(
                    seeds=seeds, initial_energy=float(e), initial_fear=0.70,
                    initial_care_available=0.80, care_mode="severe_graded_soft",
                    severe_soft_gain=float(g), care_min_energy=float(me))
                for me in min_energies
            }
            for g in gains
        }
        for e in energies
    }


def _quantile_sorted(values, q: float) -> float:
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def severe_soft_tail_risk(seeds=range(40), p_harm: float = 0.45, initial_fear: float = 0.70) -> dict:
    """Per-seed tail risk (median/p90/min/max) for no-care vs hard severe vs soft gain1/gain3."""
    configs = {
        "nocare": {},
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 1.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 3.0},
    }
    metrics = ("harms", "high_fear_steps", "unmet_integral", "novelty", "cares", "safe_probes")
    out = {}
    for name, kw in configs.items():
        runs = [simulate_grounded_loop(seed=s, steps=400, p_harm=p_harm, initial_fear=initial_fear, **kw)
                for s in seeds]
        row = {}
        for key in metrics:
            vals = [r[key] for r in runs]
            row[key] = {
                "mean": sum(vals) / len(vals),
                "median": _quantile_sorted(vals, 0.5),
                "p90": _quantile_sorted(vals, 0.9),
                "min": min(vals),
                "max": max(vals),
            }
        out[name] = row
    return out


def post_harm_recovery_stats(seeds=range(40), steps: int = 400, p_harm: float = 0.45,
                             initial_fear: float = 0.70) -> dict:
    """After each harm, what is the next action and how long until explore resumes?"""
    configs = {
        "nocare": {},
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 1.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 3.0},
    }
    result = {}
    for name, kw in configs.items():
        harm_events = 0
        waits = []
        within = {1: 0, 3: 0, 5: 0, 10: 0}
        next_counts = {}
        for s in seeds:
            r = simulate_grounded_loop(seed=s, steps=steps, p_harm=p_harm, initial_fear=initial_fear, **kw)
            acts = r["actions"]
            for i in r["harm_steps"]:
                harm_events += 1
                nxt = acts[i + 1] if i + 1 < len(acts) else "none"
                next_counts[nxt] = next_counts.get(nxt, 0) + 1
                wait = None
                for k in range(1, len(acts) - i):
                    if acts[i + k] == "explore":
                        wait = k
                        break
                if wait is not None:
                    waits.append(wait)
                    for t in within:
                        if wait <= t:
                            within[t] += 1
        resolved = len(waits)
        result[name] = {
            "harm_events": harm_events,
            "explore_resolved": resolved,
            "unresolved": harm_events - resolved,
            "mean_wait_to_explore": (sum(waits) / resolved) if resolved else None,
            "within_1": within[1] / resolved if resolved else 0.0,
            "within_3": within[3] / resolved if resolved else 0.0,
            "within_5": within[5] / resolved if resolved else 0.0,
            "within_10": within[10] / resolved if resolved else 0.0,
            "next_counts": next_counts,
            "next_explore_frac": next_counts.get("explore", 0) / harm_events,
            "next_avoid_frac": next_counts.get("avoid", 0) / harm_events,
            "next_seek_care_frac": next_counts.get("seek_care", 0) / harm_events,
        }
    return result


def post_care_protection_comparison(seeds=range(40), protects=(0, 2, 6, 10, 15, 20, 25, 30, 40, 60)) -> dict:
    """After-care protection window: converts would-be explore to safe_probe for k steps."""
    configs = {
        "hard_severe_08": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "soft_gain1": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 1.0},
        "soft_gain3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                       "severe_soft_gain": 3.0},
    }
    return {
        name: {
            str(int(k)): summarize_grounded_loop(seeds=seeds, initial_fear=0.70,
                                                  post_care_protect_steps=int(k), **kw)
            for k in protects
        }
        for name, kw in configs.items()
    }


def post_care_protection_boundary(seeds=range(40), protects=(0, 30)) -> dict:
    """Protection-window boundary across danger levels, initial fear, and initial energy."""
    def one(**base):
        return {
            "nocare": summarize_grounded_loop(seeds=seeds, **base),
            "hard": {str(int(k)): summarize_grounded_loop(
                seeds=seeds, post_care_protect_steps=int(k), initial_care_available=0.80,
                care_mode="severe_graded", **base) for k in protects},
            "soft_g3": {str(int(k)): summarize_grounded_loop(
                seeds=seeds, post_care_protect_steps=int(k), initial_care_available=0.80,
                care_mode="severe_graded_soft", severe_soft_gain=3.0, **base) for k in protects},
        }
    return {
        "danger": {str(float(ph)): one(p_harm=float(ph), initial_fear=0.70) for ph in (0.20, 0.45, 0.70)},
        "initial_fear": {str(float(f)): one(p_harm=0.45, initial_fear=float(f)) for f in (0.10, 0.30, 0.50, 0.70, 0.90)},
        "energy": {str(float(e)): one(p_harm=0.45, initial_fear=0.70, initial_energy=float(e)) for e in (0.15, 0.50, 0.80)},
    }


def protection_window_tail_risk(seeds=range(40), p_harm: float = 0.45, initial_fear: float = 0.70) -> dict:
    """Per-seed median/p90/min/max for no-care vs hard/g3 k0/k30 and g1 k30."""
    configs = [
        ("nocare", {}),
        ("hard_k0", {"initial_care_available": 0.80, "care_mode": "severe_graded", "post_care_protect_steps": 0}),
        ("hard_k30", {"initial_care_available": 0.80, "care_mode": "severe_graded", "post_care_protect_steps": 30}),
        ("soft_g3_k0", {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                        "severe_soft_gain": 3.0, "post_care_protect_steps": 0}),
        ("soft_g3_k30", {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 3.0, "post_care_protect_steps": 30}),
        ("soft_g1_k30", {"initial_care_available": 0.80, "care_mode": "severe_graded_soft",
                         "severe_soft_gain": 1.0, "post_care_protect_steps": 30}),
    ]
    metrics = ("harms", "high_fear_steps", "unmet_integral", "novelty", "cares", "safe_probes")
    out = {}
    for name, kw in configs:
        runs = [simulate_grounded_loop(seed=s, steps=400, p_harm=p_harm, initial_fear=initial_fear, **kw)
                for s in seeds]
        row = {}
        for key in metrics:
            vals = [r[key] for r in runs]
            row[key] = {
                "mean": sum(vals) / len(vals),
                "median": _quantile_sorted(vals, 0.5),
                "p90": _quantile_sorted(vals, 0.9),
                "min": min(vals),
                "max": max(vals),
            }
        out[name] = row
    return out


def harm_guard_comparison(seeds=range(40), initial_fears=(0.10, 0.70)) -> dict:
    """Post-harm guard (after injury) vs post-care guard vs both, in no-care/hard/g3."""
    out = {}
    for f in initial_fears:
        base = {"p_harm": 0.45, "initial_fear": float(f)}
        modes = {
            "nocare": {},
            "hard": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
            "g3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0},
        }
        guards = {
            "none": {},
            "postharm30": {"post_harm_protect_steps": 30},
            "postcare30": {"post_care_protect_steps": 30},
            "both30": {"post_care_protect_steps": 30, "post_harm_protect_steps": 30},
        }
        out[str(float(f))] = {
            m: {g: summarize_grounded_loop(seeds=seeds, **base, **mk, **gk)
                for g, gk in guards.items()}
            for m, mk in modes.items()
        }
    return out


def harm_guard_boundary(seeds=range(40)) -> dict:
    """Post-harm brake / both guards across danger, initial fear, initial energy (40-seed grid)."""
    def cell(**base):
        cfgs = {
            "nocare_none": {},
            "nocare_harm30": {"post_harm_protect_steps": 30},
            "hard_none": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
            "hard_both30": {"initial_care_available": 0.80, "care_mode": "severe_graded",
                            "post_care_protect_steps": 30, "post_harm_protect_steps": 30},
            "g3_none": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0},
            "g3_both30": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0,
                          "post_care_protect_steps": 30, "post_harm_protect_steps": 30},
        }
        return {name: summarize_grounded_loop(seeds=seeds, **base, **kw) for name, kw in cfgs.items()}
    return {
        "danger": {str(float(ph)): cell(p_harm=float(ph), initial_fear=0.70) for ph in (0.20, 0.45, 0.70)},
        "initial_fear": {str(float(f)): cell(p_harm=0.45, initial_fear=float(f)) for f in (0.10, 0.50, 0.90)},
        "energy": {str(float(e)): cell(p_harm=0.45, initial_fear=0.70, initial_energy=float(e)) for e in (0.15, 0.50, 0.80)},
    }


def harm_guard_duration_sweep(seeds=range(40), ks=(0, 6, 10, 15, 20, 30)) -> dict:
    """Post-harm guard duration k with/without post-care30; reveals jump at k30."""
    return {
        "nocare_no_postcare": {
            str(int(k)): summarize_grounded_loop(seeds=seeds, initial_fear=0.70, p_harm=0.45,
                                                  post_harm_protect_steps=int(k))
            for k in ks
        },
        "hard_with_postcare30": {
            str(int(k)): summarize_grounded_loop(seeds=seeds, initial_fear=0.70, p_harm=0.45,
                                                  initial_care_available=0.80, care_mode="severe_graded",
                                                  post_care_protect_steps=30, post_harm_protect_steps=int(k))
            for k in ks
        },
        "g3_with_postcare30": {
            str(int(k)): summarize_grounded_loop(seeds=seeds, initial_fear=0.70, p_harm=0.45,
                                                  initial_care_available=0.80, care_mode="severe_graded_soft",
                                                  severe_soft_gain=3.0, post_care_protect_steps=30,
                                                  post_harm_protect_steps=int(k))
            for k in ks
        },
    }


def fatigue_guard_sweep(seeds=range(40), guards=(0.0, 0.35, 0.45, 0.55, 0.65, 0.75)) -> dict:
    """Explore->rest when energy<=guard while explore would otherwise be chosen; tests extra fatigue caution."""
    contexts = {
        "f0.7_e0.8": dict(initial_fear=0.70, initial_energy=0.80, p_harm=0.45),
        "f0.7_e0.5": dict(initial_fear=0.70, initial_energy=0.50, p_harm=0.45),
        "f0.7_e0.15": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45),
        "f0.1_e0.8": dict(initial_fear=0.10, initial_energy=0.80, p_harm=0.45),
    }
    return {
        name: {str(float(g)): summarize_grounded_loop(seeds=seeds, fatigue_guard_energy=float(g), **base)
               for g in guards}
        for name, base in contexts.items()
    }


def harm_guard_duration_tail(seeds=range(40), ks=(0, 20, 30, 60)) -> dict:
    """Per-seed tails for harm-guard duration k under nocare-only, hard+postcare30, g3+postcare30."""
    metrics = ("harms", "high_fear_steps", "unmet_integral", "novelty", "cares",
               "safe_probes", "rests", "explores")
    modes = {
        "nocare": {},
        "hard": {"initial_care_available": 0.80, "care_mode": "severe_graded"},
        "g3": {"initial_care_available": 0.80, "care_mode": "severe_graded_soft", "severe_soft_gain": 3.0},
    }
    out = {}
    for mode, base in modes.items():
        out[mode] = {}
        for k in ks:
            extra = dict(base, post_harm_protect_steps=int(k))
            if mode != "nocare":
                extra["post_care_protect_steps"] = 30
            runs = [simulate_grounded_loop(seed=s, steps=400, initial_fear=0.70, p_harm=0.45, **extra)
                    for s in seeds]
            row = {}
            for key in metrics:
                vals = [r[key] for r in runs]
                row[key] = {
                    "mean": sum(vals) / len(vals),
                    "median": _quantile_sorted(vals, 0.5),
                    "p90": _quantile_sorted(vals, 0.9),
                    "min": min(vals),
                    "max": max(vals),
                }
            out[mode][str(int(k))] = row
    return out


def soft_gain_escalation(seeds=range(40)) -> dict:
    """Soft-gain 3/5/8 vs hard under postcare30+harm guard, across fear/energy and k30/60."""
    contexts = {
        "f0.1_k30": dict(initial_fear=0.10, p_harm=0.45, post_harm_protect_steps=30),
        "f0.5_k30": dict(initial_fear=0.50, p_harm=0.45, post_harm_protect_steps=30),
        "f0.7_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
        "f0.9_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.7_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
        "f0.5_k60": dict(initial_fear=0.50, p_harm=0.45, post_harm_protect_steps=60),
        "f0.7_k60": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=60),
        "f0.9_k60": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=60),
    }
    modes = {
        "hard": dict(initial_care_available=0.80, care_mode="severe_graded"),
        "soft_gain3": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "soft_gain5": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=5.0),
        "soft_gain8": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=8.0),
    }
    out = {}
    for ctx, base in contexts.items():
        out[ctx] = {}
        for name, mk in modes.items():
            runs = [simulate_grounded_loop(seed=s, steps=400, post_care_protect_steps=30, **base, **mk)
                    for s in seeds]
            row = {
                "mean_harms": sum(r["harms"] for r in runs) / len(runs),
                "mean_high_fear_steps": sum(r["high_fear_steps"] for r in runs) / len(runs),
                "high_fear_median": _quantile_sorted([r["high_fear_steps"] for r in runs], 0.5),
                "high_fear_p90": _quantile_sorted([r["high_fear_steps"] for r in runs], 0.9),
                "high_fear_max": max(r["high_fear_steps"] for r in runs),
                "mean_unmet": sum(r["unmet_integral"] for r in runs) / len(runs),
                "mean_novelty": sum(r["novelty"] for r in runs) / len(runs),
                "mean_cares": sum(r["cares"] for r in runs) / len(runs),
                "mean_safe_probes": sum(r["safe_probes"] for r in runs) / len(runs),
                "mean_rests": sum(r["rests"] for r in runs) / len(runs),
                "mean_explores": sum(r["explores"] for r in runs) / len(runs),
                "mean_low_energy_steps": sum(r["low_energy_steps"] for r in runs) / len(runs),
                "total_crashes": sum(r["crashes"] for r in runs),
            }
            out[ctx][name] = row
    return out


def care_reliability_sweep(seeds=range(40), cares=(0.80, 0.90, 0.95, 1.00)) -> dict:
    """Care availability/reliability sweep for hard/g3/g5 with postcare30+harm30, per-seed high-fear tails."""
    contexts = {
        "f0.90_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "f0.70_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.70_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
    }
    modes = {
        "hard": dict(care_mode="severe_graded"),
        "soft_gain3": dict(care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "soft_gain5": dict(care_mode="severe_graded_soft", severe_soft_gain=5.0),
    }
    out = {}
    for ctx, base in contexts.items():
        out[ctx] = {}
        for nm, mk in modes.items():
            out[ctx][nm] = {}
            for care in cares:
                runs = [simulate_grounded_loop(seed=s, steps=400, initial_care_available=float(care),
                                               post_care_protect_steps=30, **base, **mk) for s in seeds]
                hf = [r["high_fear_steps"] for r in runs]
                def mean(key):
                    return sum(r[key] for r in runs) / len(runs)
                out[ctx][nm][str(float(care))] = {
                    "mean_harms": mean("harms"),
                    "mean_high_fear_steps": mean("high_fear_steps"),
                    "high_fear_median": _quantile_sorted(hf, 0.5),
                    "high_fear_p90": _quantile_sorted(hf, 0.9),
                    "high_fear_max": max(hf),
                    "mean_unmet": mean("unmet_integral"),
                    "mean_novelty": mean("novelty"),
                    "mean_cares": mean("cares"),
                    "mean_safe_probes": mean("safe_probes"),
                    "mean_rests": mean("rests"),
                    "mean_explores": mean("explores"),
                    "mean_low_energy_steps": mean("low_energy_steps"),
                    "total_crashes": sum(r["crashes"] for r in runs),
                }
    return out


def high_gain_reliability_sweep(seeds=range(40)) -> dict:
    """High soft gain (5/8/12/20) x care reliability (.8/.9/1.0) vs hard, for extreme/deep-fatigue tails."""
    contexts = {
        "f0.90_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.70_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
        "f0.70_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
    }
    configs = [
        ("hard_c0.8", "severe_graded", None, 0.80),
        ("hard_c1.0", "severe_graded", None, 1.00),
    ]
    for gain in (5.0, 8.0, 12.0, 20.0):
        for care in (0.80, 0.90, 1.00):
            configs.append((f"g{int(gain)}_c{care:.1f}", "severe_graded_soft", gain, care))
    out = {}
    for ctx, base in contexts.items():
        out[ctx] = {}
        for name, mode, gain, care in configs:
            kw = dict(base, care_mode=mode, initial_care_available=care, post_care_protect_steps=30)
            if gain is not None:
                kw["severe_soft_gain"] = gain
            runs = [simulate_grounded_loop(seed=s, steps=400, **kw) for s in seeds]
            hf = [r["high_fear_steps"] for r in runs]
            def mean(key):
                return sum(r[key] for r in runs) / len(runs)
            out[ctx][name] = {
                "mean_harms": mean("harms"),
                "mean_high_fear_steps": mean("high_fear_steps"),
                "high_fear_median": _quantile_sorted(hf, 0.5),
                "high_fear_p90": _quantile_sorted(hf, 0.9),
                "high_fear_max": max(hf),
                "mean_unmet": mean("unmet_integral"),
                "mean_novelty": mean("novelty"),
                "mean_cares": mean("cares"),
                "mean_safe_probes": mean("safe_probes"),
                "mean_rests": mean("rests"),
                "mean_explores": mean("explores"),
                "mean_low_energy_steps": mean("low_energy_steps"),
                "total_crashes": sum(r["crashes"] for r in runs),
            }
    return out


def fear_boost_sweep(seeds=range(40), boosts=(0.0, 2.0, 4.0, 8.0, 16.0)) -> dict:
    """Test state-scaled gain boost above fear .70 (severe_fear_boost) for g3/g5, care .8/1.0."""
    contexts = {
        "f0.90_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "f0.70_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.70_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
    }
    modes = {
        "g3_c0.8": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "g3_c1.0": dict(initial_care_available=1.00, care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "g5_c0.8": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=5.0),
        "g5_c1.0": dict(initial_care_available=1.00, care_mode="severe_graded_soft", severe_soft_gain=5.0),
    }
    return {
        ctx: {
            nm: {str(float(b)): summarize_grounded_loop(seeds=seeds, post_care_protect_steps=30,
                                                        severe_fear_boost=float(b), **base, **mk)
                 for b in boosts}
            for nm, mk in modes.items()
        }
        for ctx, base in contexts.items()
    }


def urgency_escalation_sweep(seeds=range(40), escalations=(0.0, 0.25, 0.5, 1.0, 2.0)) -> dict:
    """Missed-care urgency escalation (severe_soft_escalation) for g3/g5 x care.8/1.0 across contexts."""
    contexts = {
        "f0.90_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "f0.70_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.70_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
        "f0.10_k30": dict(initial_fear=0.10, p_harm=0.45, post_harm_protect_steps=30),
        "f0.50_k30": dict(initial_fear=0.50, p_harm=0.45, post_harm_protect_steps=30),
    }
    modes = {
        "g3_c0.8": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "g3_c1.0": dict(initial_care_available=1.00, care_mode="severe_graded_soft", severe_soft_gain=3.0),
        "g5_c0.8": dict(initial_care_available=0.80, care_mode="severe_graded_soft", severe_soft_gain=5.0),
        "g5_c1.0": dict(initial_care_available=1.00, care_mode="severe_graded_soft", severe_soft_gain=5.0),
    }
    out = {}
    for ctx, base in contexts.items():
        out[ctx] = {}
        for nm, mk in modes.items():
            out[ctx][nm] = {}
            for esc in escalations:
                runs = [simulate_grounded_loop(seed=s, steps=400, post_care_protect_steps=30,
                                               severe_soft_escalation=float(esc), **base, **mk) for s in seeds]
                hf = [r["high_fear_steps"] for r in runs]
                def mean(key):
                    return sum(r[key] for r in runs) / len(runs)
                out[ctx][nm][str(float(esc))] = {
                    "mean_harms": mean("harms"),
                    "mean_high_fear_steps": mean("high_fear_steps"),
                    "high_fear_median": _quantile_sorted(hf, 0.5),
                    "high_fear_p90": _quantile_sorted(hf, 0.9),
                    "high_fear_max": max(hf),
                    "mean_unmet": mean("unmet_integral"),
                    "mean_novelty": mean("novelty"),
                    "mean_cares": mean("cares"),
                    "mean_safe_probes": mean("safe_probes"),
                    "mean_rests": mean("rests"),
                    "mean_explores": mean("explores"),
                    "mean_low_energy_steps": mean("low_energy_steps"),
                    "total_crashes": sum(r["crashes"] for r in runs),
                }
    return out


def triple_combo_sweep(seeds=range(40), escalations=(0.0, 0.25, 0.5, 1.0, 2.0)) -> dict:
    """Gain (g3/g5/g8) x care1.0 x escalation: test limited stacking/saturation."""
    contexts = {
        "f0.90_k30": dict(initial_fear=0.90, p_harm=0.45, post_harm_protect_steps=30),
        "e0.15_f0.70_k30": dict(initial_fear=0.70, initial_energy=0.15, p_harm=0.45, post_harm_protect_steps=30),
        "f0.70_k30": dict(initial_fear=0.70, p_harm=0.45, post_harm_protect_steps=30),
    }
    out = {}
    for ctx, base in contexts.items():
        out[ctx] = {}
        for gain in (3.0, 5.0, 8.0):
            out[ctx][f"g{int(gain)}_c1.0"] = {}
            for esc in escalations:
                runs = [simulate_grounded_loop(seed=s, steps=400, initial_care_available=1.0,
                                               care_mode="severe_graded_soft", severe_soft_gain=gain,
                                               severe_soft_escalation=float(esc), post_care_protect_steps=30,
                                               **base) for s in seeds]
                hf = [r["high_fear_steps"] for r in runs]
                def mean(key):
                    return sum(r[key] for r in runs) / len(runs)
                out[ctx][f"g{int(gain)}_c1.0"][str(float(esc))] = {
                    "mean_harms": mean("harms"),
                    "mean_high_fear_steps": mean("high_fear_steps"),
                    "high_fear_median": _quantile_sorted(hf, 0.5),
                    "high_fear_p90": _quantile_sorted(hf, 0.9),
                    "high_fear_max": max(hf),
                    "mean_unmet": mean("unmet_integral"),
                    "mean_novelty": mean("novelty"),
                    "mean_cares": mean("cares"),
                    "mean_safe_probes": mean("safe_probes"),
                    "mean_rests": mean("rests"),
                    "mean_explores": mean("explores"),
                    "mean_low_energy_steps": mean("low_energy_steps"),
                    "total_crashes": sum(r["crashes"] for r in runs),
                }
    return out
