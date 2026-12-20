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


class SafetyCueLearner:
    """Delta-rule learning of which neutral cue predicts safety/relief.
    Cue keys are opaque; no words or LLM are used."""

    def __init__(self, cues=("A", "B"), alpha: float = 0.25, initial: float = 0.0):
        self.alpha = float(alpha)
        self.value = {str(c): float(initial) for c in cues}

    def observe(self, cue: str, outcome: float) -> float:
        cue = str(cue)
        v = self.value.get(cue, 0.0)
        v += self.alpha * (float(outcome) - v)
        self.value[cue] = v
        return v

    def prefer(self, cues):
        cues = list(cues)
        if not cues:
            return None
        return max(cues, key=lambda c: (self.value.get(str(c), 0.0), str(c)))


class DualTraceSafetyLearner:
    """S2-8 candidate: fast behavior value (used immediately) + slow latent
    safety trace that accelerates *positive* reacquisition, while extinction
    of the fast value stays fast. No words/LLM."""

    def __init__(self, alpha_fast: float = 0.05, alpha_slow: float = 0.005,
                 boost: float = 2.0, max_alpha: float = 0.5):
        self.alpha_fast = float(alpha_fast)
        self.alpha_slow = float(alpha_slow)
        self.boost = float(boost)
        self.max_alpha = float(max_alpha)
        self.fast = 0.0
        self.slow = 0.0

    def observe(self, outcome: float) -> dict:
        y = float(outcome)
        a = self.alpha_fast
        if y > 0 and self.slow > self.fast:
            a = min(self.max_alpha, a * (1.0 + self.boost * (self.slow - self.fast)))
        self.fast += a * (y - self.fast)
        self.slow += self.alpha_slow * (y - self.slow)
        return {"fast": self.fast, "slow": self.slow, "alpha_used": a}


def reacquisition_trials_fast(extinct_trials: int = 60, alpha: float = 0.05,
                              target: float = 0.75) -> dict:
    """Reference: single fast delta trace, learn 180 care, extinguish, re-learn."""
    l = SafetyCueLearner(("S1",), alpha=alpha)
    for _ in range(180):
        l.observe("S1", 1.0)
    for _ in range(int(extinct_trials)):
        l.observe("S1", 0.0)
    v_ext = l.value["S1"]
    k = 0
    while l.value["S1"] < target and k < 500:
        l.observe("S1", 1.0); k += 1
    return {"extinct_trials": int(extinct_trials), "safety_after_extinction": v_ext,
            "reacquire_trials_to_target": k, "safety_after": l.value["S1"]}


def reacquisition_trials_dual(extinct_trials: int = 60, alpha_fast: float = 0.05,
                              alpha_slow: float = 0.005, boost: float = 2.0,
                              target: float = 0.75) -> dict:
    """S2-8 dual-trace candidate: fast behavior + slow latent trace."""
    l = DualTraceSafetyLearner(alpha_fast, alpha_slow, boost)
    for _ in range(180):
        l.observe(1.0)
    for _ in range(int(extinct_trials)):
        l.observe(0.0)
    fast_ext = l.fast; slow_ext = l.slow
    k = 0
    while l.fast < target and k < 500:
        l.observe(1.0); k += 1
    return {"extinct_trials": int(extinct_trials),
            "fast_after_extinction": fast_ext, "slow_after_extinction": slow_ext,
            "reacquire_trials_to_target": k, "fast_after": l.fast, "slow_after": l.slow}


def simulate_slow_behavior_tradeoff(weight_slow: float = 0.0,
                                    extinct_trials: int = 60,
                                    gate: float = 0.75) -> dict:
    """S2-9 candidate: behavior safety B = clip(fast + weight_slow*slow).
    Measure how many absent-care trials until B drops below gate, and how many
    care-return trials until B reaches gate, after `extinct_trials` absence.
    Toy only; no words/LLM."""
    l = DualTraceSafetyLearner()
    for _ in range(180):
        l.observe(1.0)
    # extinction to below gate
    k_ext = 0
    while min(1.0, l.fast + weight_slow * l.slow) >= gate and k_ext < 500:
        l.observe(0.0); k_ext += 1
    after_first_gate = {"fast": l.fast, "slow": l.slow,
                        "behavior": min(1.0, l.fast + weight_slow * l.slow)}
    # continue extinction to requested total
    remaining = max(0, int(extinct_trials) - k_ext)
    for _ in range(remaining):
        l.observe(0.0)
    fast_ext, slow_ext = l.fast, l.slow
    beh_ext = min(1.0, fast_ext + weight_slow * slow_ext)
    # reacquire
    k_re = 0
    while min(1.0, l.fast + weight_slow * l.slow) < gate and k_re < 500:
        l.observe(1.0); k_re += 1
    return {"weight_slow": float(weight_slow), "extinct_trials_total": int(extinct_trials),
            "trials_to_below_gate": k_ext,
            "fast_at_below_gate": after_first_gate["fast"],
            "slow_at_below_gate": after_first_gate["slow"],
            "fast_after_extinction": fast_ext, "slow_after_extinction": slow_ext,
            "behavior_after_extinction": beh_ext,
            "reacquire_trials_to_gate": k_re,
            "fast_after_reacquire": l.fast, "slow_after_reacquire": l.slow}


def simulate_slow_danger_tradeoff(weight_slow: float = 0.0,
                                  harm_trials: int = 120,
                                  gate: float = 0.75) -> dict:
    """S2-10: a cue first learns safety (+1), then becomes harmful (-1).
    Behavior B=clip(fast + weight_slow*slow) is "approach/safety expectation";
    count how many harmful trials B stays >= gate (continued approach) and
    how many it takes to fall below gate. Toy only; no words/LLM."""
    l = DualTraceSafetyLearner()
    for _ in range(180):
        l.observe(1.0)
    before = min(1.0, l.fast + weight_slow * l.slow)
    harm_exposures = 0
    trials_to_stop = None
    trace = []
    for n in range(1, int(harm_trials) + 1):
        l.observe(-1.0)
        b = min(1.0, l.fast + weight_slow * l.slow)
        trace.append(b)
        if b >= gate:
            harm_exposures += 1
        elif trials_to_stop is None:
            trials_to_stop = n
    return {"weight_slow": float(weight_slow), "harm_trials": int(harm_trials),
            "behavior_before_harm": before,
            "harm_exposures_while_approaching": harm_exposures,
            "trials_to_stop_approaching": trials_to_stop,
            "fast_after": l.fast, "slow_after": l.slow,
            "behavior_after": trace[-1] if trace else before,
            "min_behavior": min(trace) if trace else before}


def simulate_context_safety(context_sensitive: bool = True, seed: int = 0,
                            pretrain: int = 240, test_trials: int = 120,
                            alpha: float = 0.1) -> dict:
    """S2-11: same caregiver cue A is soothing (+1) in a safe context and
    harmful (-1) in a danger context; B is neutral in both. A context-sensitive
    delta learner should approach A only in safe context; a context-blind cue
    learner pools the two outcomes. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    keys = (("safe:A", "safe:B", "danger:A", "danger:B") if context_sensitive
            else ("safe:A", "danger:A"))
    # For blind learner reserve two common keys; observe outcomes pooled on A.
    learner = SafetyCueLearner(keys, alpha=alpha)
    for _ in range(int(pretrain)):
        ctx = "safe" if rng.random() < 0.5 else "danger"
        outcome_a = 1.0 if ctx == "safe" else -1.0
        if context_sensitive:
            learner.observe(f"{ctx}:A", outcome_a); learner.observe(f"{ctx}:B", 0.0)
        else:
            learner.observe("safe:A", outcome_a)  # pooled A (both contexts)
    if context_sensitive:
        v = {c: learner.value[f"{c}:A"] for c in ("safe", "danger")}
    else:
        pooled = learner.value["safe:A"]
        v = {"safe": pooled, "danger": pooled}
    # test: choose A (cue) if its expected safety > .2; avoid if < -.2;
    # in the ambiguous middle choose B as a neutral alternative.
    stats = {"safe_approach_A": 0, "danger_avoid_A": 0, "danger_approach_A": 0, "safe_avoid_A": 0}
    for _ in range(int(test_trials)):
        ctx = "safe" if rng.random() < 0.5 else "danger"
        choice_A = v[ctx] > 0.2
        if ctx == "safe":
            stats["safe_approach_A" if choice_A else "safe_avoid_A"] += 1
        else:
            stats["danger_approach_A" if choice_A else "danger_avoid_A"] += 1
    n_safe = stats["safe_approach_A"] + stats["safe_avoid_A"]
    n_danger = stats["danger_approach_A"] + stats["danger_avoid_A"]
    accuracy = 0.5 * ((stats["safe_approach_A"] / max(1, n_safe)) +
                      (stats["danger_avoid_A"] / max(1, n_danger)))
    return {"context_sensitive": bool(context_sensitive),
            "learned_A_safe": v["safe"], "learned_A_danger": v["danger"],
            "context_gap": v["safe"] - v["danger"],
            "safe_approach_rate": stats["safe_approach_A"] / max(1, n_safe),
            "danger_avoid_rate": stats["danger_avoid_A"] / max(1, n_danger),
            "context_discrimination_accuracy": accuracy}


class KernelSafetyGeneralizer:
    """S2-12: safety value generalizes across nearby context vectors via an
    RBF similarity kernel; no words/LLM. Unknown far contexts stay near 0."""

    def __init__(self, sigma: float = 0.25, initial: float = 0.0,
                 min_similarity: float = 0.05):
        self.sigma = float(sigma)
        self.initial = float(initial)
        self.min_similarity = float(min_similarity)
        self.examples = []  # (x tuple, outcome)

    def observe(self, x, outcome: float) -> None:
        self.examples.append((tuple(float(v) for v in x), float(outcome)))

    def predict(self, x) -> float:
        import math
        if not self.examples:
            return self.initial
        x = tuple(float(v) for v in x)
        num = 0.0; den = 0.0
        max_w = 0.0
        s2 = max(1e-12, self.sigma * self.sigma)
        for xi, yi in self.examples:
            d2 = sum((a - b) ** 2 for a, b in zip(x, xi))
            w = math.exp(-d2 / (2.0 * s2))
            num += w * yi; den += w; max_w = max(max_w, w)
        # Confidence gate: a tiny normalized average of two far, almost equally
        # tiny weights must not become a confident prediction (overgeneralization).
        if den < 1e-12 or max_w < self.min_similarity:
            return self.initial
        return num / den


class TableSafetyLearner:
    """S2-12 baseline: exact context table only; unfamiliar contexts = 0."""

    def __init__(self):
        self.values = {}

    def observe(self, x, outcome: float) -> None:
        self.values[tuple(float(v) for v in x)] = float(outcome)

    def predict(self, x) -> float:
        return self.values.get(tuple(float(v) for v in x), 0.0)


def simulate_context_generalization(sigma: float = 0.25) -> dict:
    """Train on safe center (0,0)->+1 and danger (1,0)->-1; probe nearby and
    far novel contexts with kernel vs exact table (no words/LLM)."""
    kernel = KernelSafetyGeneralizer(sigma=sigma)
    table = TableSafetyLearner()
    for _ in range(20):
        kernel.observe((0.0, 0.0), 1.0); table.observe((0.0, 0.0), 1.0)
        kernel.observe((1.0, 0.0), -1.0); table.observe((1.0, 0.0), -1.0)
    probes = {"safe_center": (0.0, 0.0), "near_safe": (0.1, 0.0),
              "between": (0.5, 0.0), "near_danger": (0.9, 0.0),
              "danger_center": (1.0, 0.0), "far_novel": (0.0, 3.0)}
    rows = []
    for name, x in probes.items():
        rows.append({"probe": name, "x": list(x),
                     "kernel_prediction": kernel.predict(x),
                     "table_prediction": table.predict(x)})
    return {"sigma": float(sigma), "rows": rows}


def simulate_separation(pretrain: bool = True, absent: bool = False, steps: int = 60,
                        caregiver: str = "A", other: str = "B", alpha: float = 0.25) -> dict:
    """Toy caregiver-conditioning simulation.

    Pretraining: caregiver cue A predicts relief outcome +1; neutral cue B
    predicts 0. During test, A is either present (soothes proportional to its
    learned value) or absent (a separation signal proportional to value A);
    A can be "chosen"/approached when need (tension above a small threshold)
    and it is available. No language/LLM.
    """
    learner = SafetyCueLearner((caregiver, other), alpha=alpha)
    if pretrain:
        for _ in range(48):
            learner.observe(caregiver, 1.0)
            learner.observe(other, 0.0)
    tension = 0.55
    energy = 0.55
    approach_A = 0
    trace = []
    for _ in range(int(steps)):
        vA = learner.value.get(caregiver, 0.0)
        need = max(0.0, tension - 0.2)
        if absent:
            # Separation distress is proportional to the learned safety value.
            tension += 0.035 * vA
        else:
            # Caregiver present: relief proportional to learned safety value;
            # if the body needs comfort, the cue is approached.
            tension -= 0.04 * vA
            if need > 0.15 and vA > 0.5:
                approach_A += 1
        # ordinary homeostatic recovery/decay
        tension = max(0.0, tension * 0.99)
        energy = min(1.0, energy + 0.004)
        trace.append(tension)
    half = len(trace) // 2
    return {"pretrain": bool(pretrain), "absent": bool(absent),
            "caregiver_value": learner.value.get(caregiver, 0.0),
            "other_value": learner.value.get(other, 0.0),
            "approach_A_steps": approach_A,
            "mean_tension": statistics.mean(trace),
            "first_half_tension": statistics.mean(trace[:half]) if half else None,
            "final_tension": trace[-1] if trace else tension,
            "empty_phase_tension": trace[-1] if trace else tension}


def simulate_caregiving_style(reliability: float = 1.0, seed: int = 0,
                              pretrain: int = 180, test_steps: int = 120,
                              alpha: float = 0.05, explore_gate: float = 0.75) -> dict:
    """Toy S2-4: probabilistic caregiving -> learned safety value -> secure-base
    exploration of a novel option, with separation tension on caregiver absence.
    No words/LLM. Candidate behavior model only."""
    import random
    rng = random.Random(seed)
    reliability = max(0.0, min(1.0, float(reliability)))
    learner = SafetyCueLearner(("A", "B"), alpha=alpha)
    for _ in range(int(pretrain)):
        present = rng.random() < reliability
        learner.observe("A", 1.0 if present else 0.0)
        learner.observe("B", 0.0)
    vA = learner.value.get("A", 0.0)
    state = BodyState(energy=0.6, tension=0.55, tension_history=[0.55] * 8,
                      growth=GrowthNeed(level=0.5))
    options = make_options()
    novelty_steps = 0; approach = 0; low_energy = 0
    trace = []
    for _ in range(int(test_steps)):
        present = rng.random() < reliability
        if present:
            state.tension = max(0.0, state.tension - 0.04 * vA)
            if state.tension > 0.2 and vA > 0.5:
                approach += 1
        else:
            state.tension = max(0.0, state.tension + 0.035 * vA)
        if state.energy <= 0.10:
            low_energy += 1
        # secure-base: only a high safety value + available caregiver + enough
        # energy lets growth pressure turn into novelty exploration.
        if (vA >= explore_gate and present and state.energy > 0.10
                and state.growth.pressure > 0.6):
            opt = options[1]  # B = novel/risky
            novelty_steps += 1
        else:
            opt = options[0]  # A = safe/rest
        step_environment(state, opt)
        trace.append(state.tension)
    return {"reliability": reliability, "alpha": alpha, "explore_gate": explore_gate,
            "learned_safety_A": vA, "novelty_steps": novelty_steps,
            "approach_steps": approach, "low_energy_steps": low_energy,
            "mean_tension": statistics.mean(trace), "final_tension": state.tension,
            "final_energy": state.energy, "final_growth": state.growth.pressure}


def simulate_care_signal(predictability: float = 1.0, seed: int = 0,
                         pretrain: int = 180, total_care: int = 90,
                         test_steps: int = 120, alpha: float = 0.05,
                         explore_gate: float = 0.75) -> dict:
    """S2-5: hold TOTAL caregiving fixed; vary only how well a *signal* predicts
    care. Two context cues S1/S0 are learned by delta rule; high learned safety
    in S1 permits secure-base exploration of a novel option. Toy only."""
    import random
    rng = random.Random(seed)
    p = max(0.0, min(1.0, float(predictability)))
    n = int(pretrain)
    # balanced signal occurrences
    half = n // 2
    signals = [1] * half + [0] * (n - half)
    rng.shuffle(signals)
    n1 = sum(signals); n0 = n - n1
    # choose cared trials with *exact total*; care rate for S1 is .5+.5p
    k1 = int(round(n1 * (0.5 + 0.5 * p)))
    k0 = int(total_care) - k1
    k0 = max(0, min(n0, k0)); k1 = int(total_care) - k0
    k1 = max(0, min(n1, k1))
    idx1 = [i for i, s in enumerate(signals) if s == 1]; rng.shuffle(idx1)
    idx0 = [i for i, s in enumerate(signals) if s == 0]; rng.shuffle(idx0)
    cared = set(idx1[:k1]) | set(idx0[:k0])
    learner = SafetyCueLearner(("S1", "S0"), alpha=alpha)
    for i, s in enumerate(signals):
        learner.observe("S1" if s else "S0", 1.0 if i in cared else 0.0)
    v1 = learner.value["S1"]; v0 = learner.value["S0"]
    state = BodyState(energy=0.6, tension=0.55, tension_history=[0.55] * 8,
                      growth=GrowthNeed(level=0.5))
    options = make_options()
    novelty = 0; approach_s1 = 0; trace = []
    for _ in range(int(test_steps)):
        s = 1 if rng.random() < 0.5 else 0
        v = v1 if s else v0
        # felt safety: expected care above .5 soothes, below .5 raises tension
        state.tension = max(0.0, state.tension + 0.04 * (0.5 - v))
        if s == 1 and v > 0.5 and state.tension > 0.2:
            approach_s1 += 1
        if v >= explore_gate and state.energy > 0.10 and state.growth.pressure > 0.6:
            opt = options[1]; novelty += 1
        else:
            opt = options[0]
        step_environment(state, opt)
        trace.append(state.tension)
    return {"predictability": p, "total_care": len(cared),
            "signal_S1_n": n1, "signal_S0_n": n0,
            "care_given_S1": k1, "care_given_S0": k0,
            "learned_safety_S1": v1, "learned_safety_S0": v0,
            "safety_gap": v1 - v0,
            "novelty_steps": novelty, "approach_s1_steps": approach_s1,
            "mean_tension": statistics.mean(trace), "final_tension": state.tension}


def simulate_care_signal_extinction(predictability: float = 1.0,
                                    extinct_trials: int = 0, seed: int = 0,
                                    pretrain: int = 180, total_care: int = 90,
                                    test_steps: int = 120, alpha: float = 0.05,
                                    explore_gate: float = 0.75) -> dict:
    """S2-6: learn a predictive care signal, then let S1 predict no care for
    `extinct_trials`; measure decay of safety value and later secure-base
    exploration. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    p = max(0.0, min(1.0, float(predictability)))
    n = int(pretrain); half = n // 2
    signals = [1] * half + [0] * (n - half); rng.shuffle(signals)
    n1 = sum(signals); n0 = n - n1
    k1 = int(round(n1 * (0.5 + 0.5 * p)))
    k0 = max(0, min(n0, int(total_care) - k1)); k1 = max(0, min(n1, int(total_care) - k0))
    idx1 = [i for i, s in enumerate(signals) if s == 1]; rng.shuffle(idx1)
    idx0 = [i for i, s in enumerate(signals) if s == 0]; rng.shuffle(idx0)
    cared = set(idx1[:k1]) | set(idx0[:k0])
    learner = SafetyCueLearner(("S1", "S0"), alpha=alpha)
    for i, s in enumerate(signals):
        learner.observe("S1" if s else "S0", 1.0 if i in cared else 0.0)
    v1_before = learner.value["S1"]; v0 = learner.value["S0"]
    for _ in range(int(extinct_trials)):
        learner.observe("S1", 0.0)
    v1_after = learner.value["S1"]
    state = BodyState(energy=0.6, tension=0.55, tension_history=[0.55] * 8,
                      growth=GrowthNeed(level=0.5))
    options = make_options(); novelty = 0; trace = []
    for _ in range(int(test_steps)):
        s = 1 if rng.random() < 0.5 else 0
        v = v1_after if s else v0
        state.tension = max(0.0, state.tension + 0.04 * (0.5 - v))
        if v >= explore_gate and state.energy > 0.10 and state.growth.pressure > 0.6:
            opt = options[1]; novelty += 1
        else:
            opt = options[0]
        step_environment(state, opt); trace.append(state.tension)
    return {"predictability": p, "extinct_trials": int(extinct_trials),
            "total_care_pretrain": len(cared),
            "safety_S1_before_extinction": v1_before,
            "safety_S1_after_extinction": v1_after,
            "safety_S0": v0, "novelty_steps": novelty,
            "mean_tension": statistics.mean(trace), "final_tension": state.tension}


def delta_trials_to_threshold(initial: float, target: float = 0.75,
                              alpha: float = 0.05) -> int:
    """Trials of outcome=1 needed for a delta learner from initial to target."""
    import math
    initial = max(0.0, min(0.999999, float(initial)))
    target = max(initial, min(0.999999, float(target)))
    if target <= initial:
        return 0
    return int(math.ceil(math.log((1.0 - target) / (1.0 - initial)) / math.log(1.0 - float(alpha))))


def simulate_care_signal_reacquisition(extinct_trials: int = 60,
                                        reacquire_trials: int = 20,
                                        seed: int = 0, pretrain: int = 180,
                                        total_care: int = 90, test_steps: int = 120,
                                        alpha: float = 0.05,
                                        explore_gate: float = 0.75) -> dict:
    """S2-7: after extinction, caregiver care returns for S1; measure re-trust
    and secure-base exploration. Simple delta learner; no extra savings term."""
    import random
    rng = random.Random(seed)
    n = int(pretrain); half = n // 2
    signals = [1] * half + [0] * (n - half); rng.shuffle(signals)
    n1 = sum(signals); n0 = n - n1
    idx1 = [i for i, s in enumerate(signals) if s == 1]; rng.shuffle(idx1)
    idx0 = [i for i, s in enumerate(signals) if s == 0]; rng.shuffle(idx0)
    cared = set(idx1[:min(n1, int(total_care))]) | set(idx0[:max(0, int(total_care) - min(n1, int(total_care)))])
    learner = SafetyCueLearner(("S1", "S0"), alpha=alpha)
    for i, s in enumerate(signals):
        learner.observe("S1" if s else "S0", 1.0 if i in cared else 0.0)
    v_before_ext = learner.value["S1"]; v0 = learner.value["S0"]
    for _ in range(int(extinct_trials)):
        learner.observe("S1", 0.0)
    v_after_ext = learner.value["S1"]
    for _ in range(int(reacquire_trials)):
        learner.observe("S1", 1.0)
    v_after_re = learner.value["S1"]
    state = BodyState(energy=0.6, tension=0.55, tension_history=[0.55] * 8,
                      growth=GrowthNeed(level=0.5))
    options = make_options(); novelty = 0; trace = []
    for _ in range(int(test_steps)):
        s = 1 if rng.random() < 0.5 else 0
        v = v_after_re if s else v0
        state.tension = max(0.0, state.tension + 0.04 * (0.5 - v))
        if v >= explore_gate and state.energy > 0.10 and state.growth.pressure > 0.6:
            opt = options[1]; novelty += 1
        else:
            opt = options[0]
        step_environment(state, opt); trace.append(state.tension)
    return {"extinct_trials": int(extinct_trials), "reacquire_trials": int(reacquire_trials),
            "safety_before_extinction": v_before_ext,
            "safety_after_extinction": v_after_ext,
            "safety_after_reacquisition": v_after_re,
            "novelty_steps": novelty, "mean_tension": statistics.mean(trace),
            "final_tension": state.tension}


def simulate_shadow_longrun(energy: float = 0.5, growth_level: float = 0.0,
                            tension_norm: float = 1.0,
                            tension_history_norm: list | None = None,
                            steps: int = 480, seed: int = 0) -> dict:
    """S2-14: shadow long-run of the homeostatic candidate from real-like
    initial body numbers. Uses toy A/B options and GrowthNeed; NOT live P2."""
    state = BodyState(energy=float(energy), tension=float(tension_norm),
                      tension_history=list(tension_history_norm or [float(tension_norm)] * 8),
                      growth=GrowthNeed(level=float(growth_level)))
    options = make_options()
    counts = {"A": 0, "B": 0}; low_energy = 0; novelty = 0
    energies = []; tensions = []; growths = []
    for _ in range(int(steps)):
        if state.energy <= 0.10:
            low_energy += 1
        opt = choose_option(state, options, policy="homeostatic")
        step_environment(state, opt)
        counts[opt.key] += 1; novelty += int(opt.novelty > 0)
        energies.append(state.energy); tensions.append(state.tension)
        growths.append(state.growth.pressure)
    return {"steps": int(steps),
            "initial": {"energy": float(energy), "growth_level": float(growth_level),
                        "tension_norm": float(tension_norm)},
            "A_safe_rest_steps": counts["A"], "B_novelty_steps": counts["B"],
            "novelty_fraction": novelty / max(1, int(steps)),
            "low_energy_steps": low_energy,
            "mean_energy": statistics.mean(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None,
            "mean_growth": statistics.mean(growths) if growths else None,
            "final_energy": state.energy, "final_tension": state.tension,
            "final_growth": state.growth.pressure}


def make_stochastic_options():
    """A safe/restful (mean +.11 energy, -.05 tension); B novel/risky
    (mean -.115 energy, +.165 tension). Outcomes sampled per step later."""
    return [Option("A", delta_energy=0.11, delta_tension=-0.05, novelty=0.0, risk=0.0),
            Option("B", delta_energy=-0.115, delta_tension=0.165, novelty=1.0, risk=0.3)]


def simulate_stochastic_homeostasis(growth_threshold: float = 0.6, seed: int = 0,
                                    steps: int = 240) -> dict:
    """S2-15: stochastic A/B outcomes + homeostatic candidate with tunable
    growth threshold. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                      growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    novelty = 0; low_energy = 0; severe_low = 0
    energies = []; tensions = []; growths = []
    for _ in range(int(steps)):
        if state.energy <= 0.10:
            low_energy += 1
        if state.energy <= 0.01:
            severe_low += 1
        opt = choose_option(state, options, growth_threshold=growth_threshold)
        if opt.key == "A":
            de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
        else:
            de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
        state.energy = min(1.0, max(0.0, state.energy + de))
        state.tension = max(0.0, state.tension + dt)
        state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                            safe_margin=0.05, attempted_leave=False)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension)
        growths.append(state.growth.pressure)
    return {"growth_threshold": float(growth_threshold), "seed": seed, "steps": int(steps),
            "novelty_steps": novelty, "novelty_fraction": novelty / max(1, int(steps)),
            "low_energy_steps": low_energy, "severe_low_energy_steps": severe_low,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None,
            "mean_growth": statistics.mean(growths) if growths else None,
            "final_energy": state.energy}


def simulate_safety_modulated_exploration(reliability: float = 1.0,
                                           seed: int = 0, steps: int = 240,
                                           pretrain: int = 180, alpha: float = 0.05,
                                           threshold_secure: float = 0.2,
                                           threshold_insecure: float = 0.8) -> dict:
    """S2-16: a learned safety value (from probabilistic care) shifts the
    growth threshold for exploring a risky novel option in a stochastic A/B
    environment. High learned safety -> lower threshold -> more exploration.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    rel = max(0.0, min(1.0, float(reliability)))
    learner = SafetyCueLearner(("A",), alpha=alpha)
    for _ in range(int(pretrain)):
        present = rng.random() < rel
        learner.observe("A", 1.0 if present else 0.0)
    safety = learner.value["A"]
    eff_threshold = threshold_insecure - (threshold_insecure - threshold_secure) * safety
    state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                      growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    novelty = 0; low_energy = 0; energies = []; tensions = []; growths = []
    for _ in range(int(steps)):
        if state.energy <= 0.10:
            low_energy += 1
        opt = choose_option(state, options, growth_threshold=eff_threshold)
        if opt.key == "A":
            de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
        else:
            de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
        state.energy = min(1.0, max(0.0, state.energy + de))
        state.tension = max(0.0, state.tension + dt)
        state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                            safe_margin=0.05, attempted_leave=False)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension)
        growths.append(state.growth.pressure)
    return {"reliability": rel, "learned_safety": safety,
            "effective_growth_threshold": eff_threshold, "steps": int(steps),
            "novelty_steps": novelty, "novelty_fraction": novelty / max(1, int(steps)),
            "low_energy_steps": low_energy, "min_energy": min(energies) if energies else None,
            "mean_energy": statistics.mean(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None,
            "mean_growth": statistics.mean(growths) if growths else None}


def decide_under_safety_conflict(values, conflict_threshold: float = 0.5,
                                 approval_threshold: float = 0.2) -> str:
    """S2-17: combine multiple safety cues. Conflicting positive/negative cues
    above conflict_threshold -> hesitate; both safe -> explore; both harmful ->
    avoid; otherwise hesitate. No words/LLM."""
    vals = [float(v) for v in values]
    if not vals:
        return "hesitate"
    if max(vals) - min(vals) > float(conflict_threshold) and max(vals) > 0 and min(vals) < 0:
        return "hesitate"
    m = sum(vals) / len(vals)
    if m >= approval_threshold and min(vals) >= 0:
        return "explore"
    if m <= -approval_threshold and max(vals) <= 0:
        return "avoid"
    return "hesitate"


def simulate_conflict_exploration(strategy: str = "conflict_aware", seed: int = 0,
                                  steps: int = 240, caregiver_safety: float = 1.0,
                                  environment_safety: float = -0.4) -> dict:
    """S2-17 stochastic A/B: caregiver cue safe (+1) but environmental cue
    somewhat unsafe (-.4). 'conflict_aware' hesitates under this conflict (rest);
    'average_only' averages to .3 and lowers growth threshold, exploring.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                      growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    decision = decide_under_safety_conflict([caregiver_safety, environment_safety])
    if strategy == "average_only":
        safety = 0.5 * (caregiver_safety + environment_safety)
        effective_threshold = 0.8 - 0.6 * safety
        mode = "explore" if safety > 0.2 else "hesitate"
    elif strategy == "conflict_aware":
        effective_threshold = 0.2 if decision == "explore" else (0.8 if decision == "hesitate" else 1.2)
        mode = decision
    else:
        raise ValueError(strategy)
    novelty = 0; low_energy = 0; avoid_steps = 0; energies = []; tensions = []
    for _ in range(int(steps)):
        if state.energy <= 0.10:
            low_energy += 1
        if mode == "hesitate":
            opt = options[0]  # safe rest when uncertain
        elif mode == "avoid":
            opt = options[0]; avoid_steps += 1
        else:
            opt = choose_option(state, options, growth_threshold=effective_threshold)
        if opt.key == "A":
            de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
        else:
            de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
        state.energy = min(1.0, max(0.0, state.energy + de))
        state.tension = max(0.0, state.tension + dt)
        state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                            safe_margin=0.05, attempted_leave=False)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension)
    return {"strategy": strategy, "decision": decision, "mode": mode,
            "effective_growth_threshold": effective_threshold,
            "novelty_steps": novelty, "novelty_fraction": novelty / max(1, int(steps)),
            "hesitation_rate": 1.0 if mode == "hesitate" else 0.0,
            "low_energy_steps": low_energy,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None}


def simulate_conflict_probe(strategy: str = "probe", env_truth: float = 0.8,
                            seed: int = 0, steps: int = 240, max_probes: int = 8,
                            care_safety: float = 1.0, env_initial: float = -0.4) -> dict:
    """S2-18: when caregiving (+1) and environment (-.4) cues conflict, a small
    probe can reduce uncertainty: it costs a little energy/tension and observes
    noisy environment evidence, updating the environment belief. If truth is
    safe the conflict resolves to explore; if truly dangerous it resolves to
    avoiding (after at most max_probes). strategy: probe / freeze / average.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    env = float(env_initial); care = float(care_safety)
    state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                      growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    probes = 0; novelty = 0; low_energy = 0; avoid = 0; freeze = 0
    energies = []; tensions = []; envs = []
    for _ in range(int(steps)):
        if state.energy <= 0.10:
            low_energy += 1
        decision = decide_under_safety_conflict([care, env])
        mode = decision
        if strategy == "average":
            mean_safety = 0.5 * (care + env)
            if mean_safety > 0.2:
                mode = "explore"
            elif mean_safety < -0.2:
                mode = "avoid"
            else:
                mode = "hesitate"
        elif strategy == "freeze":
            if decision == "hesitate":
                mode = "hesitate"
        elif strategy != "probe":
            raise ValueError(strategy)
        if mode == "explore":
            opt = choose_option(state, options, growth_threshold=0.2)
            if opt.key == "A":
                de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
            else:
                de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
            state.energy = min(1.0, max(0.0, state.energy + de))
            state.tension = max(0.0, state.tension + dt)
            state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                                safe_margin=0.05, attempted_leave=False)
        elif mode == "hesitate" and strategy == "probe":
            if probes < int(max_probes):
                # small probe: a little energy/tension cost, noisy evidence
                state.energy = max(0.0, state.energy - 0.02)
                state.tension = state.tension + 0.02
                observed = float(env_truth) + rng.uniform(-0.25, 0.25)
                env += 0.2 * (observed - env)
                probes += 1
            elif env < 0:
                avoid += 1
                state.energy = min(1.0, state.energy + 0.11); state.tension = max(0.0, state.tension - 0.05)
            else:
                # conflict may have resolved positively; small exploration
                opt = choose_option(state, options, growth_threshold=0.2)
                if opt.key == "B":
                    novelty += 1; state.energy = max(0.0, state.energy - 0.08); state.tension += 0.12
                    state.growth.update(state.energy, 0.05, new_region=True, safe_margin=0.05, attempted_leave=False)
        else:
            # avoid or freeze: rest at home
            if mode == "avoid": avoid += 1
            else: freeze += 1
            state.energy = min(1.0, state.energy + 0.11)
            state.tension = max(0.0, state.tension - 0.05)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension); envs.append(env)
    return {"strategy": strategy, "env_truth": float(env_truth), "steps": int(steps),
            "probes": probes, "novelty_steps": novelty, "avoid_steps": avoid, "freeze_steps": freeze,
            "low_energy_steps": low_energy,
            "final_env_belief": env, "mean_env_belief": statistics.mean(envs) if envs else None,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None}


def simulate_risky_probe(strategy: str = "risk_aware", env_truth: float = -0.8,
                         injury_prob: float = 0.5, seed: int = 0, steps: int = 120,
                         max_probes: int = 8) -> dict:
    """S2-19: probing a possibly dangerous environment can hurt. naive_probe
    keeps probing (up to max) even when hurt/evidence bad; risk_aware_probe
    stops probing if energy is low, after an injury, or after repeated bad
    evidence, and rests/avoids. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    p_inj = max(0.0, min(1.0, float(injury_prob)))
    env = -0.4
    state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                      growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    probes = 0; injuries = 0; novelty = 0; avoid = 0; freeze = 0
    stopped_after_injury = False
    energies = []; tensions = []; envs = []
    for _ in range(int(steps)):
        decision = decide_under_safety_conflict([1.0, env])
        if decision == "explore":
            opt = choose_option(state, options, growth_threshold=0.2)
            if opt.key == "A":
                de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
            else:
                de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
            state.energy = min(1.0, max(0.0, state.energy + de))
            state.tension = max(0.0, state.tension + dt)
            state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                                safe_margin=0.05, attempted_leave=False)
        elif decision == "avoid":
            avoid += 1
            state.energy = min(1.0, state.energy + 0.11); state.tension = max(0.0, state.tension - 0.05)
        else:  # hesitate
            can_probe = probes < int(max_probes)
            if strategy == "freeze":
                can_probe = False
            elif strategy == "risk_aware":
                if state.energy <= 0.35 or stopped_after_injury:
                    can_probe = False
                if probes >= 3 and env < -0.2:
                    can_probe = False
            if can_probe:
                probes += 1
                state.energy = max(0.0, state.energy - 0.02)
                state.tension += 0.02
                if rng.random() < p_inj:
                    injuries += 1
                    state.energy = max(0.0, state.energy - 0.30)
                    state.tension += 0.40
                    stopped_after_injury = True
                observed = float(env_truth) + rng.uniform(-0.25, 0.25)
                env += 0.2 * (observed - env)
            else:
                if strategy == "risk_aware" and not stopped_after_injury and state.energy <= 0.35:
                    freeze += 1  # too tired: rest instead of probing
                elif env < 0:
                    avoid += 1
                else:
                    freeze += 1
                state.energy = min(1.0, state.energy + 0.11)
                state.tension = max(0.0, state.tension - 0.05)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension); envs.append(env)
    return {"strategy": strategy, "env_truth": float(env_truth),
            "injury_prob": p_inj, "probes": probes, "injuries": injuries,
            "stopped_after_injury": stopped_after_injury,
            "novelty_steps": novelty, "avoid_steps": avoid, "freeze_steps": freeze,
            "final_env_belief": env,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "mean_tension": statistics.mean(tensions) if tensions else None}


def simulate_risk_learning(strategy: str = "risk_learner", seed: int = 0,
                           steps: int = 200, switch_step: int = 80,
                           env_danger: float = -0.8, env_safe: float = 0.8,
                           injury_prob: float = 0.6, risk_threshold: float = 0.45,
                           risk_decay: float = 0.005, max_total_probes: int = 8) -> dict:
    """S2-20: environment changes from dangerous to safe at switch_step.
    naive: probes up to max_total_probes regardless; risk_aware_stop: permanent
    stop after first injury; risk_learner: risk belief rises with injuries,
    decays over time, and gates future probing. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    env = -0.4; state = BodyState(energy=0.8, tension=0.2, tension_history=[0.2] * 8,
                                  growth=GrowthNeed(level=0.2))
    options = make_stochastic_options()
    probes = 0; injuries = 0; injuries_danger = 0; injuries_safe = 0
    novelty = 0; avoid = 0; rest = 0; stopped_after_injury = False
    risk_belief = 0.0
    trace = []
    for step in range(int(steps)):
        phase_safe = step >= int(switch_step)
        truth = float(env_safe) if phase_safe else float(env_danger)
        inj_p = 0.0 if phase_safe else float(injury_prob)
        decision = decide_under_safety_conflict([1.0, env])
        if decision == "explore":
            opt = choose_option(state, options, growth_threshold=0.2)
            if opt.key == "A":
                de = rng.uniform(0.06, 0.16); dt = rng.uniform(-0.08, -0.02)
            else:
                de = rng.uniform(-0.20, -0.03); dt = rng.uniform(0.08, 0.25); novelty += 1
            state.energy = min(1.0, max(0.0, state.energy + de))
            state.tension = max(0.0, state.tension + dt)
            state.growth.update(state.energy, 0.05, new_region=(opt.key == "B"),
                                safe_margin=0.05, attempted_leave=False)
        elif decision == "avoid":
            avoid += 1
            state.energy = min(1.0, state.energy + 0.11); state.tension = max(0.0, state.tension - 0.05)
        else:
            can_probe = True
            if strategy == "naive":
                can_probe = probes < int(max_total_probes)
            elif strategy == "risk_aware_stop":
                can_probe = not stopped_after_injury
            elif strategy == "risk_learner":
                can_probe = (risk_belief < risk_threshold) and (state.energy > 0.35)
            else:
                raise ValueError(strategy)
            if can_probe:
                probes += 1
                state.energy = max(0.0, state.energy - 0.02); state.tension += 0.02
                injured = rng.random() < inj_p
                if injured:
                    injuries += 1
                    if phase_safe: injuries_safe += 1
                    else: injuries_danger += 1
                    state.energy = max(0.0, state.energy - 0.30); state.tension += 0.40
                    risk_belief += 0.5 * (1.0 - risk_belief)
                    stopped_after_injury = True
                else:
                    risk_belief += 0.2 * (0.0 - risk_belief)
                observed = truth + rng.uniform(-0.25, 0.25)
                env += 0.2 * (observed - env)
            else:
                rest += 1
                # if not probing due to risk/timeout: avoid when belief negative,
                # otherwise rest/consolidate.
                if env < 0:
                    avoid += 0
                if strategy != "risk_learner" and stopped_after_injury:
                    pass
                state.energy = min(1.0, state.energy + 0.11); state.tension = max(0.0, state.tension - 0.05)
                if strategy == "risk_learner" and state.energy <= 0.35:
                    rest += 1
        risk_belief = max(0.0, risk_belief * (1.0 - float(risk_decay)))
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        trace.append({"step": step, "safe_phase": phase_safe, "env_belief": env,
                      "risk_belief": risk_belief, "energy": state.energy})
    return {"strategy": strategy, "steps": int(steps), "switch_step": int(switch_step),
            "probes": probes, "injuries": injuries,
            "injuries_danger": injuries_danger, "injuries_safe": injuries_safe,
            "novelty_steps": novelty, "avoid_steps": avoid, "rest_steps": rest,
            "final_env_belief": env, "final_risk_belief": risk_belief,
            "final_energy": state.energy,
            "min_energy": min(x["energy"] for x in trace) if trace else None,
            "mean_energy_danger": statistics.mean(x["energy"] for x in trace[:int(switch_step)]),
            "mean_energy_safe": statistics.mean(x["energy"] for x in trace[int(switch_step):]) if trace[int(switch_step):] else None}


def simulate_cue_fear(strategy: str = "cue_specific", seed: int = 0,
                      steps: int = 240, danger_steps: int = 100,
                      injury_prob: float = 0.5, fear_threshold: float = 0.5,
                      fear_decay: float = 0.01) -> dict:
    """S2-21: cue-specific avoidance memory vs generalized fear.
    Two contexts A/B alternate. A is temporarily dangerous (injury prob) for
    danger_steps, then safe; B always safe. Approaching a cue with fear >=
    threshold is avoided. Cue-specific learning updates the approached cue only;
    generalized learning raises fear for both cues after any injury.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    fear = {"A": 0.0, "B": 0.0}
    injuries = 0; avoid_A = 0; avoid_B = 0; appr_A = 0; appr_B = 0
    inj_A_danger = 0; inj_A_safe = 0
    for step in range(int(steps)):
        cue = "A" if rng.random() < 0.5 else "B"
        dangerous = (cue == "A" and step < int(danger_steps))
        f = max(fear["A"], fear["B"]) if strategy == "generalized" else fear[cue]
        if strategy not in ("cue_specific", "generalized"):
            raise ValueError(strategy)
        if f >= fear_threshold:
            if cue == "A": avoid_A += 1
            else: avoid_B += 1
        else:
            if cue == "A": appr_A += 1
            else: appr_B += 1
            injured = dangerous and (rng.random() < float(injury_prob))
            if injured:
                injuries += 1
                if step < int(danger_steps): inj_A_danger += 1
                else: inj_A_safe += 1
                if strategy == "cue_specific":
                    fear["A"] += 0.5 * (1.0 - fear["A"])
                else:
                    for c in fear:
                        fear[c] += 0.5 * (1.0 - fear[c])
            else:
                # safe exposure lowers fear for the approached cue
                if strategy == "cue_specific":
                    fear[cue] += 0.08 * (0.0 - fear[cue])
                else:
                    # generalized fear also lowers on a safe exposure (both cues)
                    for c in fear:
                        fear[c] += 0.08 * (0.0 - fear[c])
        for c in fear:
            fear[c] = max(0.0, fear[c] * (1.0 - float(fear_decay)))
    return {"strategy": strategy, "steps": int(steps), "danger_steps": int(danger_steps),
            "injuries": injuries, "injuries_A_danger": inj_A_danger,
            "injuries_A_safe": inj_A_safe,
            "approach_A": appr_A, "approach_B": appr_B,
            "avoid_A": avoid_A, "avoid_B": avoid_B,
            "final_fear_A": fear["A"], "final_fear_B": fear["B"]}


class ExactFearMemory:
    """S2-22 baseline: only the exact injured context is feared."""

    def __init__(self):
        self.injured = set()

    def hurt(self, x) -> None:
        self.injured.add(tuple(float(v) for v in x))

    def fear(self, x) -> float:
        return 1.0 if tuple(float(v) for v in x) in self.injured else 0.0


class KernelFearMemory:
    """S2-22: fear spreads over nearby context vectors via an RBF bump;
    multiple injuries combine as 1-prod(1-a*exp(...)). No words/LLM."""

    def __init__(self, amplitude: float = 0.8, sigma: float = 0.25):
        self.amplitude = float(amplitude)
        self.sigma = float(sigma)
        self.injuries = []

    def hurt(self, x, amplitude_scale: float = 1.0) -> None:
        self.injuries.append((tuple(float(v) for v in x),
                              float(self.amplitude) * float(amplitude_scale)))

    def fear(self, x) -> float:
        import math
        x = tuple(float(v) for v in x)
        kept = 1.0
        s2 = max(1e-12, self.sigma * self.sigma)
        for xi, amp in self.injuries:
            d2 = sum((a - b) ** 2 for a, b in zip(x, xi))
            f = amp * math.exp(-d2 / (2.0 * s2))
            kept *= (1.0 - max(0.0, min(1.0, f)))
        return 1.0 - kept


def simulate_fear_generalization(mode: str = "kernel", sigma: float = 0.25,
                                 amplitude: float = 0.8, threshold: float = 0.4) -> dict:
    """S2-22: one injury at A=(0,0), B=(1,0) safe. Probe fear/avoid decisions
    at near-A, B, middle, far contexts. Toy only; no words/LLM."""
    if mode == "exact":
        mem = ExactFearMemory()
    elif mode == "kernel":
        mem = KernelFearMemory(amplitude=amplitude, sigma=sigma)
    else:
        raise ValueError(mode)
    mem.hurt((0.0, 0.0))
    probes = {"A_injured": (0.0, 0.0), "near_A": (0.1, 0.0),
              "middle": (0.5, 0.0), "B_safe": (1.0, 0.0), "far_novel": (0.0, 3.0)}
    rows = []
    for name, x in probes.items():
        fval = float(mem.fear(x))
        rows.append({"probe": name, "x": list(x), "fear": fval,
                     "avoid": fval >= float(threshold)})
    return {"mode": mode, "sigma": float(sigma), "threshold": float(threshold),
            "rows": rows}


def simulate_fear_extinction(exposures: int = 0, eta: float = 0.3,
                             sigma: float = 0.25, amplitude: float = 0.8,
                             threshold: float = 0.4,
                             sigma_exposure: float | None = None) -> dict:
    """S2-23: one injury at A=(0,0) creates a kernel fear field (S2-22);
    safe exposures at near_A=(0.1,0) reduce fear locally (and some spillover to
    A/neighbouring points). Reports fear/avoid decisions after k exposures.
    Toy only; no words/LLM."""
    import math
    points = {"A_actual_injury": (0.0, 0.0), "near_A_exposure": (0.1, 0.0),
              "middle": (0.5, 0.0), "B_safe": (1.0, 0.0), "far_novel": (0.0, 3.0)}
    injury = (0.0, 0.0); exposure_x = (0.1, 0.0)
    s2 = max(1e-12, sigma * sigma)
    s2e = max(1e-12, (sigma if sigma_exposure is None else sigma_exposure) ** 2)
    def k(x, loc, s2v=None):
        _s = s2 if s2v is None else s2v
        return math.exp(-sum((a - b) ** 2 for a, b in zip(x, loc)) / (2.0 * _s))
    fears = {}
    for name, x in points.items():
        fears[name] = amplitude * k(x, injury)
    for _ in range(int(exposures)):
        for name, x in points.items():
            # safe exposure reduces fear with local generalization; a weak
            # global extinction floor is applied only locally (kernel).
            fears[name] = max(0.0, fears[name] * (1.0 - float(eta) * k(x, exposure_x, s2e)))
    return {"exposures": int(exposures), "eta": float(eta), "sigma": float(sigma),
            "sigma_exposure": float(sigma if sigma_exposure is None else sigma_exposure),
            "threshold": float(threshold),
            "points": {name: {"fear": float(fears[name]),
                              "avoid": bool(fears[name] >= threshold)}
                       for name in points},
            "A_still_dangerous_note": "A injury is NOT removed; only exposure at near_A occurred"}


def simulate_verified_exposure(eta: float = 0.3, sigma: float = 0.25,
                               amplitude: float = 0.8, threshold: float = 0.4,
                               safe_exposures_near_A: int = 0,
                               safe_exposures_A: int = 0) -> dict:
    """S2-25: evidence-gated extinction. Safe exposure at a context only
    reduces fear at that context; it does not generalize to unverified places.
    A remains feared unless A itself has directly observed safe outcomes.
    Toy only; no words/LLM."""
    import math
    points = {"A": (0.0, 0.0), "near_A": (0.1, 0.0),
              "middle": (0.5, 0.0), "B_safe": (1.0, 0.0)}
    s2 = max(1e-12, sigma * sigma)
    fears = {}
    for name, x in points.items():
        d2 = sum((a - b) ** 2 for a, b in zip(x, (0.0, 0.0)))
        fears[name] = amplitude * math.exp(-d2 / (2.0 * s2))
    fears["near_A"] *= (1.0 - float(eta)) ** int(safe_exposures_near_A)
    fears["A"] *= (1.0 - float(eta)) ** int(safe_exposures_A)
    return {"safe_exposures_near_A": int(safe_exposures_near_A),
            "safe_exposures_A": int(safe_exposures_A),
            "points": {name: {"fear": float(fears[name]),
                              "avoid": bool(fears[name] >= threshold)}
                       for name in points},
            "note": "only directly safe-verified contexts are reduced; A injury memory stays"}


def simulate_evidence_threshold(required_consecutive: int = 1,
                                danger_prob: float = 0.2,
                                max_trials: int = 100, seed: int = 0) -> dict:
    """S2-26: an exposure is "safe" with probability 1-danger_prob. Trust is
    cleared only after K consecutive safe observations without an injury; an
    injury resets the safe streak. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    k = max(1, int(required_consecutive)); p = max(0.0, min(1.0, float(danger_prob)))
    streak = 0; injuries = 0; safe_obs = 0
    for trial in range(1, int(max_trials) + 1):
        if rng.random() < p:
            injuries += 1; streak = 0
        else:
            safe_obs += 1; streak += 1
            if streak >= k:
                return {"required_consecutive": k, "danger_prob": p, "cleared": True,
                        "trials_to_clear": trial, "injuries_before_clear": injuries,
                        "safe_observations": safe_obs}
    return {"required_consecutive": k, "danger_prob": p, "cleared": False,
            "trials_to_clear": None, "injuries_before_clear": injuries,
            "safe_observations": safe_obs}


def simulate_evidence_with_avoidance(strategy: str = "rest_retry",
                                     required_consecutive: int = 3,
                                     danger_prob: float = 0.2,
                                     cooldown: int = 10,
                                     max_trials: int = 100,
                                     seed: int = 0) -> dict:
    """S2-27: need K consecutive safe observations to clear fear, but an injury
    can trigger avoidance/rest instead of forced exposure.
    strategy: force (no rest), stop (never retry after injury), rest_retry (rest
    for `cooldown` trials after injury, then retry). Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    k = max(1, int(required_consecutive)); p = max(0.0, min(1.0, float(danger_prob)))
    streak = 0; injuries = 0; exposures = 0; rested = 0
    cd = 0; stopped = False
    for trial in range(1, int(max_trials) + 1):
        if cd > 0:
            cd -= 1; rested += 1
            continue
        if stopped:
            rested += 1
            continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if strategy == "stop":
                stopped = True
            elif strategy == "rest_retry":
                cd = int(cooldown)
            elif strategy != "force":
                raise ValueError(strategy)
        else:
            streak += 1
            if streak >= k:
                return {"strategy": strategy, "required_consecutive": k,
                        "danger_prob": p, "cooldown": int(cooldown),
                        "cleared": True, "trials_to_clear": trial,
                        "exposures": exposures, "rested_trials": rested,
                        "injuries": injuries}
    return {"strategy": strategy, "required_consecutive": k, "danger_prob": p,
            "cooldown": int(cooldown), "cleared": False, "trials_to_clear": None,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries}


def simulate_adaptive_cooldown(strategy: str = "adaptive", danger_prob: float = 0.2,
                               required_consecutive: int = 3, initial_cooldown: int = 10,
                               cooldown_fixed: int = 15, min_cooldown: int = 1,
                               max_cooldown: int = 60, down: float = 0.7,
                               up: float = 1.5, max_trials: int = 200,
                               seed: int = 0, safe_after: int | None = None) -> dict:
    """S2-28: after an injury rest longer; after a safe exposure rest shorter
    (gradual desensitization). Compare adaptive / fixed cooldown / force.
    Need K consecutive safe observations to clear. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    p = max(0.0, min(1.0, float(danger_prob)))
    k = max(1, int(required_consecutive))
    if strategy == "adaptive":
        base_cd = int(initial_cooldown); cd = base_cd
    elif strategy == "fixed":
        base_cd = int(cooldown_fixed); cd = base_cd
    elif strategy == "force":
        base_cd = 0; cd = 0
    else:
        raise ValueError(strategy)
    streak = 0; injuries = 0; exposures = 0; rested = 0
    for trial in range(1, int(max_trials) + 1):
        if cd > 0:
            cd -= 1; rested += 1
            continue
        exposures += 1
        p_eff = 0.0 if (safe_after is not None and trial > int(safe_after)) else p
        if rng.random() < p_eff:
            injuries += 1; streak = 0
            if strategy == "adaptive":
                base_cd = int(round(min(float(max_cooldown),
                                       max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if strategy == "adaptive":
                base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= k:
                return {"strategy": strategy, "danger_prob": p, "cleared": True,
                        "trials_to_clear": trial, "exposures": exposures,
                        "rested_trials": rested, "injuries": injuries,
                        "safe_after": safe_after,
                        "cleared_after_safety_switch": bool(safe_after is not None and trial > int(safe_after))}
        cd = base_cd if strategy != "force" else 0
    return {"strategy": strategy, "danger_prob": p, "cleared": False,
            "trials_to_clear": None, "exposures": exposures,
            "rested_trials": rested, "injuries": injuries,
            "safe_after": safe_after, "cleared_after_safety_switch": False}


def simulate_safety_windows(strategy: str = "adaptive", safe_window: int = 20,
                            initial_danger: int = 100, danger_block: int = 60,
                            danger_prob: float = 0.8, total_trials: int = 500,
                            required_consecutive: int = 3, initial_cooldown: int = 10,
                            cooldown_fixed: int = 15, min_cooldown: int = 1,
                            max_cooldown: int = 60, down: float = 0.7,
                            up: float = 1.5, seed: int = 0) -> dict:
    """S2-30: after an initial danger period, alternate danger blocks and short
    safe windows. Can the candidate catch a safe window long enough to trust
    again? Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    cyc = int(safe_window) + int(danger_block)
    if strategy == "force": base_cd = 0; cd = 0
    elif strategy == "fixed": base_cd = int(cooldown_fixed); cd = base_cd
    elif strategy == "adaptive": base_cd = int(initial_cooldown); cd = base_cd
    else: raise ValueError(strategy)
    streak = 0; injuries = 0; exposures = 0; rested = 0
    for trial in range(1, int(total_trials) + 1):
        if trial <= int(initial_danger):
            p = float(danger_prob); phase_safe = False
        else:
            off = (trial - int(initial_danger) - 1) % max(1, cyc)
            phase_safe = off < int(safe_window)
            p = 0.0 if phase_safe else float(danger_prob)
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if strategy == "adaptive":
                base_cd = int(round(min(float(max_cooldown), max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if strategy == "adaptive":
                base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": strategy, "safe_window": int(safe_window),
                        "total_trials": int(total_trials), "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested,
                        "injuries": injuries}
        cd = base_cd if strategy != "force" else 0
    return {"strategy": strategy, "safe_window": int(safe_window),
            "total_trials": int(total_trials), "cleared": False,
            "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries}


def simulate_random_safety_windows(strategy: str = "adaptive", mean_safe_window: float = 40,
                                   initial_danger: int = 100, danger_block: int = 60,
                                   danger_prob: float = 0.8, total_trials: int = 1500,
                                   required_consecutive: int = 3, initial_cooldown: int = 10,
                                   cooldown_fixed: int = 15, min_cooldown: int = 1,
                                   max_cooldown: int = 60, down: float = 0.7,
                                   up: float = 1.5, seed: int = 0) -> dict:
    """S2-31: after initial danger, alternate random-length safe windows
    (uniform 1..2*mean-1, mean~mean_safe_window) with fixed danger blocks.
    Tests whether recovery depends on luck/predictability of safe windows.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    if strategy == "force": base_cd = 0; cd = 0
    elif strategy == "fixed": base_cd = int(cooldown_fixed); cd = base_cd
    elif strategy == "adaptive": base_cd = int(initial_cooldown); cd = base_cd
    else: raise ValueError(strategy)
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        p = 0.0 if phase_safe else float(danger_prob)
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if strategy == "adaptive":
                base_cd = int(round(min(float(max_cooldown), max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if strategy == "adaptive":
                base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": strategy, "mean_safe_window": ms, "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
        cd = base_cd if strategy != "force" else 0
    return {"strategy": strategy, "mean_safe_window": ms, "cleared": False,
            "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries,
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_online_cap_random_windows(mean_safe_window: float = 40,
                                       initial_danger: int = 100, danger_block: int = 60,
                                       danger_prob: float = 0.8, total_trials: int = 1500,
                                       required_consecutive: int = 3, initial_cooldown: int = 10,
                                       min_cooldown: int = 1, down: float = 0.7,
                                       up: float = 1.5, est_init: float = 6.0,
                                       est_alpha: float = 0.2, cap_mult: float = 1.5,
                                       min_cap: int = 6, max_cap: int = 30,
                                       seed: int = 0) -> dict:
    """S2-34: cap adaptive cooldown from an online estimate of observed safe-run
    lengths. Consecutive safe exposure outcomes build safe_streak; when an
    injury ends the run, est_safe_run is EMA-updated. Dynamic cap =
    clamp(round(cap_mult*est_safe_run), min_cap, max_cap). Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    base_cd = int(initial_cooldown); cd = base_cd
    est = float(est_init); streak = 0; safe_streak = 0
    injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    def dyn_cap():
        return int(max(int(min_cap), min(int(max_cap), round(float(cap_mult) * est))))
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        p = 0.0 if phase_safe else float(danger_prob)
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if safe_streak > 0:
                est += float(est_alpha) * (float(safe_streak) - est)
            safe_streak = 0
            base_cd = int(round(min(float(dyn_cap()),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1; safe_streak += 1
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "online_cap", "mean_safe_window": ms, "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "est_safe_run_final": est, "cap_final": dyn_cap(),
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
        cd = base_cd
    return {"strategy": "online_cap", "mean_safe_window": ms, "cleared": False,
            "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries,
            "est_safe_run_final": est, "cap_final": dyn_cap(),
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_elapsed_time_cap_random_windows(mean_safe_window: float = 40,
                                             initial_danger: int = 100,
                                             danger_block: int = 60,
                                             danger_prob: float = 0.8,
                                             total_trials: int = 1500,
                                             required_consecutive: int = 3,
                                             initial_cooldown: int = 10,
                                             min_cooldown: int = 1, down: float = 0.7,
                                             up: float = 1.5, est_init: float = 6.0,
                                             est_alpha: float = 0.2, cap_mult: float = 1.5,
                                             min_cap: int = 6, max_cap: int = 45,
                                             seed: int = 0) -> dict:
    """S2-35: estimate the safe-window scale from elapsed trial time between
    injuries (including cooldown/rest time, so observation is not censored by
    her own waiting). cap = clamp(round(mult*EMA(inter-injury interval)),
    min_cap, max_cap). Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    base_cd = int(initial_cooldown); cd = base_cd
    est = float(est_init); last_injury_trial = 0
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    def dyn_cap():
        return int(max(int(min_cap), min(int(max_cap), round(float(cap_mult) * est))))
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        p = 0.0 if phase_safe else float(danger_prob)
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            interval = float(trial - last_injury_trial)
            last_injury_trial = trial
            est += float(est_alpha) * (interval - est)
            base_cd = int(round(min(float(dyn_cap()),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "elapsed_time_cap", "mean_safe_window": ms, "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "est_interval_final": est, "cap_final": dyn_cap(),
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
        cd = base_cd
    return {"strategy": "elapsed_time_cap", "mean_safe_window": ms, "cleared": False,
            "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries,
            "est_interval_final": est, "cap_final": dyn_cap(),
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_cue_window_cap_random_windows(mean_safe_window: float = 40,
                                           cue_noise: float = 0.0,
                                           initial_danger: int = 100,
                                           danger_block: int = 60,
                                           danger_prob: float = 0.8,
                                           total_trials: int = 1500,
                                           required_consecutive: int = 3,
                                           initial_cooldown: int = 10,
                                           min_cooldown: int = 1, down: float = 0.7,
                                           up: float = 1.5, est_init: float = 8.0,
                                           est_alpha: float = 0.2, cap_mult: float = 1.0,
                                           min_cap: int = 6, max_cap: int = 45,
                                           seed: int = 0) -> dict:
    """S2-36: an independent safety cue is observed every trial, even while
    resting. Without depending on her own exposure count, she estimates the
    mean observed cue-high run length (EMA), and caps adaptive cooldown at
    clamp(round(cap_mult*estimate), min, max). cue_noise flips the observed cue
    with that probability per trial. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise)))
    base_cd = int(initial_cooldown); cd = base_cd
    est = float(est_init); cue_run = 0
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    def dyn_cap():
        return int(max(int(min_cap), min(int(max_cap), round(float(cap_mult) * est))))
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
        if observed_cue:
            cue_run += 1
        else:
            if cue_run > 0:
                est += float(est_alpha) * (float(cue_run) - est)
            cue_run = 0
        p = 0.0 if phase_safe else float(danger_prob)
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            base_cd = int(round(min(float(dyn_cap()),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_window_cap", "mean_safe_window": ms,
                        "cue_noise": cn, "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "est_window_final": est, "cap_final": dyn_cap(),
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
        cd = base_cd
    return {"strategy": "cue_window_cap", "mean_safe_window": ms, "cue_noise": cn,
            "cleared": False, "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries,
            "est_window_final": est, "cap_final": dyn_cap(),
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_cue_modulated_cooldown_random_windows(mean_safe_window: float = 40,
                                                   cue_noise: float = 0.0,
                                                   initial_danger: int = 100,
                                                   danger_block: int = 60,
                                                   danger_prob: float = 0.8,
                                                   total_trials: int = 1500,
                                                   required_consecutive: int = 3,
                                                   initial_cooldown: int = 10,
                                                   min_cooldown: int = 1, down: float = 0.7,
                                                   up: float = 1.5, max_cooldown: int = 45,
                                                   danger_cue_wait: int = 8,
                                                   seed: int = 0) -> dict:
    """S2-37: instead of estimating window length, the independently observed
    safety cue directly modulates waiting: high safety cue cancels current
    cooldown (venture now); low cue enforces at least max(base_cd,
    danger_cue_wait) rest. base_cd adapts to outcomes (safe *.7, injury *1.5).
    cue_noise flips the observed cue per trial. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise)))
    base_cd = int(initial_cooldown); cd = base_cd
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    cue_high_steps = 0; cue_low_steps = 0
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
        if observed_cue:
            cue_high_steps += 1
            cd = 0  # high safety cue cancels waiting: venture now
        else:
            cue_low_steps += 1
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        p = 0.0 if phase_safe else float(danger_prob)
        if rng.random() < p:
            injuries += 1; streak = 0
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_modulated", "mean_safe_window": ms, "cue_noise": cn,
                        "cleared": True, "trials_to_clear": trial,
                        "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "final_base_cd": base_cd, "cue_high_steps": cue_high_steps,
                        "cue_low_steps": cue_low_steps,
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
    return {"strategy": "cue_modulated", "mean_safe_window": ms, "cue_noise": cn,
            "cleared": False, "trials_to_clear": None, "cleared_in_safe_window": False,
            "exposures": exposures, "rested_trials": rested, "injuries": injuries,
            "final_base_cd": base_cd, "cue_high_steps": cue_high_steps,
            "cue_low_steps": cue_low_steps,
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_cue_verified_cooldown_random_windows(mean_safe_window: float = 40,
                                                  cue_noise: float = 0.0,
                                                  confirm_steps: int = 2,
                                                  initial_danger: int = 100,
                                                  danger_block: int = 60,
                                                  danger_prob: float = 0.8,
                                                  total_trials: int = 1500,
                                                  required_consecutive: int = 3,
                                                  initial_cooldown: int = 10,
                                                  min_cooldown: int = 1, down: float = 0.7,
                                                  up: float = 1.5, max_cooldown: int = 45,
                                                  danger_cue_wait: int = 8,
                                                  seed: int = 0) -> dict:
    """S2-38: high safety cue cancels waiting only after K consecutive high
    observations (confirmation gate); otherwise enforce at least max(base_cd,
    danger_cue_wait) rest. Tests whether confirmation avoids false-safe
    excursions under noisy cues. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise)))
    k_confirm = max(1, int(confirm_steps))
    base_cd = int(initial_cooldown); cd = base_cd
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    high_streak = 0
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
        if observed_cue:
            high_streak += 1
        else:
            high_streak = 0
        confirmed = high_streak >= k_confirm
        if confirmed:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        p = 0.0 if phase_safe else float(danger_prob)
        if rng.random() < p:
            injuries += 1; streak = 0
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_verified", "mean_safe_window": ms,
                        "cue_noise": cn, "confirm_steps": k_confirm, "cleared": True,
                        "trials_to_clear": trial, "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "final_base_cd": base_cd,
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
    return {"strategy": "cue_verified", "mean_safe_window": ms, "cue_noise": cn,
            "confirm_steps": k_confirm, "cleared": False, "trials_to_clear": None,
            "cleared_in_safe_window": False, "exposures": exposures,
            "rested_trials": rested, "injuries": injuries, "final_base_cd": base_cd,
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_cue_adaptive_confirmation_random_windows(mean_safe_window: float = 40,
                                                      cue_noise: float = 0.0,
                                                      initial_danger: int = 100,
                                                      danger_block: int = 60,
                                                      danger_prob: float = 0.8,
                                                      total_trials: int = 1500,
                                                      required_consecutive: int = 3,
                                                      initial_cooldown: int = 10,
                                                      min_cooldown: int = 1, down: float = 0.7,
                                                      up: float = 1.5, max_cooldown: int = 45,
                                                      danger_cue_wait: int = 8,
                                                      k_init: int = 1, k_min: int = 1,
                                                      k_max: int = 3, lower_after_successes: int = 3,
                                                      seed: int = 0) -> dict:
    """S2-39: confirmation requirement K adapts to cue reliability: a false-safe
    injury (observed high cue but injury) raises K immediately (and requires
    re-confirmation); a run of safe outcomes under high cue lowers K back toward
    1. Everything else as S2-38. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise)))
    base_cd = int(initial_cooldown); cd = base_cd
    k_confirm = int(k_init); success_streak = 0; high_streak = 0
    false_safe_injuries = 0
    streak = 0; injuries = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger); safe_durations = []
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            if phase_safe:
                remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1))
                safe_durations.append(remain)
            else:
                remain = int(danger_block)
        remain -= 1
        observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
        if observed_cue:
            high_streak += 1
        else:
            high_streak = 0
        confirmed = high_streak >= k_confirm
        if confirmed:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        p = 0.0 if phase_safe else float(danger_prob)
        if rng.random() < p:
            injuries += 1; streak = 0
            if observed_cue:
                false_safe_injuries += 1
                k_confirm = min(int(k_max), k_confirm + 1)
                high_streak = 0
                success_streak = 0
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                success_streak += 1
                if success_streak >= int(lower_after_successes):
                    k_confirm = max(int(k_min), k_confirm - 1)
                    success_streak = 0
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_adaptive_confirmation", "mean_safe_window": ms,
                        "cue_noise": cn, "cleared": True, "trials_to_clear": trial,
                        "cleared_in_safe_window": bool(phase_safe),
                        "exposures": exposures, "rested_trials": rested, "injuries": injuries,
                        "false_safe_injuries": false_safe_injuries,
                        "final_confirm_k": k_confirm, "final_base_cd": base_cd,
                        "safe_windows_seen": len(safe_durations),
                        "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}
    return {"strategy": "cue_adaptive_confirmation", "mean_safe_window": ms,
            "cue_noise": cn, "cleared": False, "trials_to_clear": None,
            "cleared_in_safe_window": False, "exposures": exposures,
            "rested_trials": rested, "injuries": injuries,
            "false_safe_injuries": false_safe_injuries,
            "final_confirm_k": k_confirm, "final_base_cd": base_cd,
            "safe_windows_seen": len(safe_durations),
            "mean_safe_duration_seen": statistics.mean(safe_durations) if safe_durations else 0.0}


def simulate_persistent_false_cue_random_windows(mean_safe_window: float = 40,
                                                 false_cue_end: int = 300,
                                                 cue_noise_after: float = 0.1,
                                                 k_mode: str = "adaptive",
                                                 fixed_k: int = 1,
                                                 false_block_danger_prob: float = 1.0,
                                                 initial_danger: int = 100,
                                                 danger_block: int = 60,
                                                 danger_prob: float = 0.8,
                                                 total_trials: int = 1500,
                                                 required_consecutive: int = 3,
                                                 initial_cooldown: int = 10,
                                                 min_cooldown: int = 1, down: float = 0.7,
                                                 up: float = 1.5, max_cooldown: int = 45,
                                                 danger_cue_wait: int = 8, k_init: int = 1,
                                                 k_min: int = 1, k_max: int = 3,
                                                 lower_after_successes: int = 3,
                                                 seed: int = 0) -> dict:
    """S2-40: a persistently false safety cue for the first `false_cue_end`
    trials (observed cue forced high while environment is dangerous at
    false_block_danger_prob), then cue noise falls to cue_noise_after and the
    random safe/danger window schedule resumes. Compare adaptive K vs fixed K.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise_after)))
    base_cd = int(initial_cooldown); cd = base_cd
    k_confirm = int(k_init if k_mode == "adaptive" else fixed_k)
    success_streak = 0; high_streak = 0
    injuries = 0; false_safe_injuries = 0
    false_block_injuries = 0; post_block_injuries = 0
    streak = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger)
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1)) if phase_safe else int(danger_block)
        remain -= 1
        in_false_block = trial <= int(false_cue_end)
        if in_false_block:
            observed_cue = True
            p = float(false_block_danger_prob)
        else:
            observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
            p = 0.0 if phase_safe else float(danger_prob)
        if observed_cue:
            high_streak += 1
        else:
            high_streak = 0
        confirmed = high_streak >= k_confirm
        if confirmed:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if in_false_block:
                false_block_injuries += 1
            else:
                post_block_injuries += 1
            if observed_cue:
                false_safe_injuries += 1
                if k_mode == "adaptive":
                    k_confirm = min(int(k_max), k_confirm + 1)
                high_streak = 0
                success_streak = 0
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                success_streak += 1
                if success_streak >= int(lower_after_successes):
                    if k_mode == "adaptive":
                        k_confirm = max(int(k_min), k_confirm - 1)
                    success_streak = 0
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": f"persistent_false_{k_mode}{fixed_k if k_mode == 'fixed' else ''}",
                        "mean_safe_window": ms, "false_cue_end": int(false_cue_end),
                        "cue_noise_after": cn, "cleared": True, "trials_to_clear": trial,
                        "exposures": exposures, "injuries": injuries,
                        "false_safe_injuries": false_safe_injuries,
                        "false_block_injuries": false_block_injuries,
                        "post_block_injuries": post_block_injuries,
                        "final_confirm_k": k_confirm, "rested_trials": rested}
    return {"strategy": f"persistent_false_{k_mode}{fixed_k if k_mode == 'fixed' else ''}",
            "mean_safe_window": ms, "false_cue_end": int(false_cue_end),
            "cue_noise_after": cn, "cleared": False, "trials_to_clear": None,
            "exposures": exposures, "injuries": injuries,
            "false_safe_injuries": false_safe_injuries,
            "false_block_injuries": false_block_injuries,
            "post_block_injuries": post_block_injuries,
            "final_confirm_k": k_confirm, "rested_trials": rested}


def simulate_cue_trust_random_windows(mean_safe_window: float = 40,
                                      false_cue_end: int = 300,
                                      cue_noise_after: float = 0.1,
                                      trust_init: float = 1.0,
                                      trust_threshold: float = 0.5,
                                      trust_loss_mult: float = 0.5,
                                      trust_gain: float = 0.15,
                                      false_block_danger_prob: float = 1.0,
                                      initial_danger: int = 100,
                                      danger_block: int = 60,
                                      danger_prob: float = 0.8,
                                      total_trials: int = 1500,
                                      required_consecutive: int = 3,
                                      initial_cooldown: int = 10,
                                      min_cooldown: int = 1, down: float = 0.7,
                                      up: float = 1.5, max_cooldown: int = 45,
                                      danger_cue_wait: int = 8,
                                      seed: int = 0) -> dict:
    """S2-41: learn trust in the safety cue. High cue + safe outcome raises
    trust; high cue + injury multiplies trust down. A high cue cancels waiting
    only if trust >= threshold; otherwise the base/avoid cooldown applies.
    Tests persistent false cue (first false_cue_end trials) then truthful noisy
    cue + random safe windows. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise_after)))
    base_cd = int(initial_cooldown); cd = base_cd
    trust = float(trust_init)
    success_streak = 0
    injuries = 0; false_safe_injuries = 0
    false_block_injuries = 0; post_block_injuries = 0
    streak = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger)
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1)) if phase_safe else int(danger_block)
        remain -= 1
        in_false_block = trial <= int(false_cue_end)
        if in_false_block:
            observed_cue = True
            p = float(false_block_danger_prob)
        else:
            observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
            p = 0.0 if phase_safe else float(danger_prob)
        if observed_cue and trust >= float(trust_threshold):
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if in_false_block:
                false_block_injuries += 1
            else:
                post_block_injuries += 1
            if observed_cue:
                false_safe_injuries += 1
                trust = max(0.0, trust * float(trust_loss_mult))
                success_streak = 0
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                success_streak += 1
                trust = min(1.0, trust + float(trust_gain))
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_trust", "mean_safe_window": ms,
                        "false_cue_end": int(false_cue_end), "cue_noise_after": cn,
                        "cleared": True, "trials_to_clear": trial,
                        "exposures": exposures, "injuries": injuries,
                        "false_safe_injuries": false_safe_injuries,
                        "false_block_injuries": false_block_injuries,
                        "post_block_injuries": post_block_injuries,
                        "final_trust": trust, "rested_trials": rested}
    return {"strategy": "cue_trust", "mean_safe_window": ms,
            "false_cue_end": int(false_cue_end), "cue_noise_after": cn,
            "cleared": False, "trials_to_clear": None,
            "exposures": exposures, "injuries": injuries,
            "false_safe_injuries": false_safe_injuries,
            "false_block_injuries": false_block_injuries,
            "post_block_injuries": post_block_injuries,
            "final_trust": trust, "rested_trials": rested}


def simulate_cue_trust_probe_random_windows(mean_safe_window: float = 40,
                                            probe_interval: int = 20,
                                            false_cue_end: int = 300,
                                            cue_noise_after: float = 0.1,
                                            heal_span: int = 0,
                                            trust_init: float = 1.0,
                                            trust_threshold: float = 0.5,
                                            trust_loss_mult: float = 0.5,
                                            trust_gain: float = 0.25,
                                            false_block_danger_prob: float = 1.0,
                                            initial_danger: int = 100,
                                            danger_block: int = 60,
                                            danger_prob: float = 0.8,
                                            total_trials: int = 1500,
                                            required_consecutive: int = 3,
                                            initial_cooldown: int = 10,
                                            min_cooldown: int = 1, down: float = 0.7,
                                            up: float = 1.5, max_cooldown: int = 45,
                                            danger_cue_wait: int = 8,
                                            seed: int = 0) -> dict:
    """S2-42: when trust is below threshold, keep a low-frequency trust probe:
    every probe_interval trials a high safety cue may trigger one test exposure.
    Safe outcome raises trust (.25); injury halves trust and enforces another
    interval. Tests escape from over-distrust lock-in without frequent risk.
    Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise_after)))
    ci = max(1, int(probe_interval))
    base_cd = int(initial_cooldown); cd = base_cd
    trust = float(trust_init); last_probe_trial = -ci
    probe_count = 0
    injuries = 0; false_safe_injuries = 0
    false_block_injuries = 0; post_block_injuries = 0
    transition_injuries = 0
    streak = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger)
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1)) if phase_safe else int(danger_block)
        remain -= 1
        in_false_block = trial <= int(false_cue_end)
        if in_false_block:
            observed_cue = True
            p = float(false_block_danger_prob)
        else:
            if int(heal_span) > 0 and trial <= int(false_cue_end) + int(heal_span):
                rel = (1.0 - cn) * float(trial - int(false_cue_end)) / float(heal_span)
                observed_cue = phase_safe if rng.random() < rel else (not phase_safe)
            else:
                observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
            p = 0.0 if phase_safe else float(danger_prob)
        allow = False
        if observed_cue:
            if trust >= float(trust_threshold):
                allow = True
            elif trial - last_probe_trial >= ci:
                allow = True
                last_probe_trial = trial
                probe_count += 1
        if allow:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if in_false_block:
                false_block_injuries += 1
            else:
                post_block_injuries += 1
                if int(heal_span) > 0 and trial <= int(false_cue_end) + int(heal_span):
                    transition_injuries += 1
            if observed_cue:
                false_safe_injuries += 1
                trust = max(0.0, trust * float(trust_loss_mult))
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                trust = min(1.0, trust + float(trust_gain))
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                return {"strategy": "cue_trust_probe", "mean_safe_window": ms,
                        "probe_interval": ci, "false_cue_end": int(false_cue_end),
                        "cue_noise_after": cn, "heal_span": int(heal_span),
                        "cleared": True, "trials_to_clear": trial,
                        "exposures": exposures, "injuries": injuries,
                        "false_safe_injuries": false_safe_injuries,
                        "false_block_injuries": false_block_injuries,
                        "transition_injuries": transition_injuries,
                        "post_block_injuries": post_block_injuries,
                        "final_trust": trust, "probes": probe_count,
                        "rested_trials": rested}
    return {"strategy": "cue_trust_probe", "mean_safe_window": ms,
            "probe_interval": ci, "false_cue_end": int(false_cue_end),
            "cue_noise_after": cn, "heal_span": int(heal_span),
            "cleared": False, "trials_to_clear": None,
            "exposures": exposures, "injuries": injuries,
            "false_safe_injuries": false_safe_injuries,
            "false_block_injuries": false_block_injuries,
            "transition_injuries": transition_injuries,
            "post_block_injuries": post_block_injuries,
            "final_trust": trust, "probes": probe_count,
            "rested_trials": rested}


def simulate_cue_worsening_full_horizon(mean_safe_window: float = 40,
                                        probe_interval: int = 20,
                                        good_until: int = 250,
                                        worsen_span: int = 300,
                                        cue_noise_good: float = 0.1,
                                        initial_danger: int = 100,
                                        danger_block: int = 60,
                                        danger_prob: float = 0.8,
                                        total_trials: int = 1000,
                                        required_consecutive: int = 3,
                                        initial_cooldown: int = 10,
                                        min_cooldown: int = 1, down: float = 0.7,
                                        up: float = 1.5, max_cooldown: int = 45,
                                        danger_cue_wait: int = 8,
                                        trust_init: float = 1.0,
                                        trust_threshold: float = 0.5,
                                        trust_loss_mult: float = 0.5,
                                        trust_gain: float = 0.25,
                                        seed: int = 0) -> dict:
    """S2-44: cue starts truthful (noise cue_noise_good), then over
    worsen_span its correctness linearly falls from (1-noise) to 0 (always
    flipped: danger shows safety, safe shows danger). Full horizon, not stopped
    at first clearance, so long-term trust/injuries can be measured. Trust +
    low-frequency probes (when trust < threshold). Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise_good)))
    rel_good = 1.0 - cn
    ci = max(1, int(probe_interval))
    base_cd = int(initial_cooldown); cd = base_cd
    trust = float(trust_init); last_probe_trial = -ci
    probe_count = 0; clearances = 0; first_clear_trial = None
    injuries = 0; false_safe_injuries = 0
    injury_good = 0; injury_worsening = 0; injury_bad = 0
    streak = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger)
    for trial in range(1, int(total_trials) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1)) if phase_safe else int(danger_block)
        remain -= 1
        if trial <= int(good_until):
            rel = rel_good
        elif trial <= int(good_until) + int(worsen_span):
            rel = rel_good * (1.0 - float(trial - int(good_until)) / float(max(1, int(worsen_span))))
        else:
            rel = 0.0
        observed_cue = phase_safe if rng.random() < rel else (not phase_safe)
        allow = False
        if observed_cue:
            if trust >= float(trust_threshold):
                allow = True
            elif trial - last_probe_trial >= ci:
                allow = True
                last_probe_trial = trial
                probe_count += 1
        if allow:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        p = 0.0 if phase_safe else float(danger_prob)
        if rng.random() < p:
            injuries += 1; streak = 0
            if trial <= int(good_until):
                injury_good += 1
            elif trial <= int(good_until) + int(worsen_span):
                injury_worsening += 1
            else:
                injury_bad += 1
            if observed_cue:
                false_safe_injuries += 1
                trust = max(0.0, trust * float(trust_loss_mult))
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                trust = min(1.0, trust + float(trust_gain))
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                clearances += 1
                if first_clear_trial is None:
                    first_clear_trial = trial
                streak = 0
    return {"strategy": "cue_worsening_full_horizon", "mean_safe_window": ms,
            "probe_interval": ci, "good_until": int(good_until),
            "worsen_span": int(worsen_span), "total_trials": int(total_trials),
            "ever_cleared": bool(clearances > 0), "clearances": clearances,
            "first_clear_trial": first_clear_trial,
            "injuries": injuries, "false_safe_injuries": false_safe_injuries,
            "injury_good": injury_good, "injury_worsening": injury_worsening,
            "injury_bad": injury_bad, "final_trust": trust,
            "probes": probe_count, "exposures": exposures, "rested_trials": rested}


def simulate_adaptive_probe_trust(mean_safe_window: float = 40, mode: str = "heal",
                                  initial_interval: int = 20, max_interval: int = 320,
                                  backoff: float = 2.0, min_interval: int = 5,
                                  reset_interval_on_success: bool = True,
                                  schedule_mode: str = "backoff",
                                  ema_alpha: float = 0.3, ema_init: float = 0.7,
                                  false_cue_end: int = 300, cue_noise_after: float = 0.1,
                                  false_block_danger_prob: float = 1.0,
                                  good_until: int = 250, worsen_span: int = 300,
                                  cue_noise_good: float = 0.1, initial_danger: int = 100,
                                  danger_block: int = 60, danger_prob: float = 0.8,
                                  total_trials: int | None = None,
                                  required_consecutive: int = 3,
                                  initial_cooldown: int = 10, min_cooldown: int = 1,
                                  down: float = 0.7, up: float = 1.5,
                                  max_cooldown: int = 45, danger_cue_wait: int = 8,
                                  trust_init: float = 1.0, trust_threshold: float = 0.5,
                                  trust_loss_mult: float = 0.5, trust_gain: float = 0.25,
                                  seed: int = 0) -> dict:
    """S2-45: probe interval backs off after failed (injurious) probes and resets
    after a successful safe probe. mode='heal': false block then truthful noisy
    cue, stop at first clearance. mode='worsen': truthful cue, then correctness
    declines to 0, full horizon. Toy only; no words/LLM."""
    import random
    rng = random.Random(seed)
    ms = max(1.0, float(mean_safe_window))
    cn = max(0.0, min(1.0, float(cue_noise_after)))
    rel_good = 1.0 - max(0.0, min(1.0, float(cue_noise_good)))
    interval = max(1, int(initial_interval)); initial_int = interval
    max_int = max(initial_int, int(max_interval))
    rate_ema = max(0.0, min(1.0, float(ema_init)))
    if schedule_mode == "ema_rate":
        interval = int(round(float(min_interval) + float(max_int - int(min_interval)) * (1.0 - rate_ema)))
        interval = max(int(min_interval), min(max_int, interval)); initial_int = interval
    base_cd = int(initial_cooldown); cd = base_cd
    trust = float(trust_init); last_probe_trial = -interval
    probe_count = 0; clearances = 0; first_clear_trial = None
    injuries = 0; false_safe_injuries = 0
    injury_block = 0; injury_post = 0
    injury_good = 0; injury_worsening = 0; injury_bad = 0
    streak = 0; exposures = 0; rested = 0
    phase_safe = False; remain = int(initial_danger)
    T = int(total_trials) if total_trials is not None else (1500 if mode == "heal" else 1000)
    for trial in range(1, T + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, int(round(2.0 * ms)) - 1)) if phase_safe else int(danger_block)
        remain -= 1
        if mode == "heal":
            in_false_block = trial <= int(false_cue_end)
            if in_false_block:
                observed_cue = True; p = float(false_block_danger_prob)
            else:
                observed_cue = phase_safe if rng.random() >= cn else (not phase_safe)
                p = 0.0 if phase_safe else float(danger_prob)
        elif mode == "worsen":
            if trial <= int(good_until):
                rel = rel_good
            elif trial <= int(good_until) + int(worsen_span):
                rel = rel_good * (1.0 - float(trial - int(good_until)) / float(max(1, int(worsen_span))))
            else:
                rel = 0.0
            observed_cue = phase_safe if rng.random() < rel else (not phase_safe)
            p = 0.0 if phase_safe else float(danger_prob)
            in_false_block = False
        else:
            raise ValueError(mode)
        allow = False
        if observed_cue:
            if trust >= float(trust_threshold):
                allow = True
            elif trial - last_probe_trial >= interval:
                allow = True
                last_probe_trial = trial
                probe_count += 1
        if allow:
            cd = 0
        else:
            cd = max(cd, max(int(base_cd), int(danger_cue_wait)))
        if cd > 0:
            cd -= 1; rested += 1; continue
        exposures += 1
        if rng.random() < p:
            injuries += 1; streak = 0
            if mode == "heal":
                if in_false_block: injury_block += 1
                else: injury_post += 1
            else:
                if trial <= int(good_until): injury_good += 1
                elif trial <= int(good_until) + int(worsen_span): injury_worsening += 1
                else: injury_bad += 1
            if observed_cue:
                false_safe_injuries += 1
                trust = max(0.0, trust * float(trust_loss_mult))
                if schedule_mode == "ema_rate":
                    rate_ema += float(ema_alpha) * (0.0 - rate_ema)
                    interval = int(round(float(min_interval) + float(max_int - int(min_interval)) * (1.0 - rate_ema)))
                    interval = max(int(min_interval), min(max_int, interval))
                else:
                    interval = min(max_int, max(int(min_interval), int(round(interval * float(backoff)))))
            base_cd = int(round(min(float(max_cooldown),
                                   max(float(min_cooldown), base_cd * float(up)))))
        else:
            streak += 1
            if observed_cue:
                trust = min(1.0, trust + float(trust_gain))
                if schedule_mode == "ema_rate":
                    rate_ema += float(ema_alpha) * (1.0 - rate_ema)
                    interval = int(round(float(min_interval) + float(max_int - int(min_interval)) * (1.0 - rate_ema)))
                    interval = max(int(min_interval), min(max_int, interval))
                elif reset_interval_on_success:
                    interval = initial_int
            base_cd = int(round(max(float(min_cooldown), base_cd * float(down))))
            if streak >= int(required_consecutive):
                clearances += 1
                if first_clear_trial is None:
                    first_clear_trial = trial
                if mode == "heal":
                    return {"strategy": "adaptive_probe_trust", "mode": mode,
                            "mean_safe_window": ms, "initial_interval": initial_int,
                            "max_interval": max_int, "backoff": float(backoff),
                            "cleared": True, "trials_to_clear": trial,
                            "injuries": injuries, "injury_block": injury_block,
                            "injury_post": injury_post,
                            "false_safe_injuries": false_safe_injuries,
                            "final_trust": trust, "final_interval": interval,
                            "probes": probe_count, "exposures": exposures,
                            "rested_trials": rested}
                streak = 0
    if mode == "heal":
        return {"strategy": "adaptive_probe_trust", "mode": mode,
                "mean_safe_window": ms, "initial_interval": initial_int,
                "max_interval": max_int, "backoff": float(backoff),
                "cleared": False, "trials_to_clear": None,
                "injuries": injuries, "injury_block": injury_block,
                "injury_post": injury_post, "false_safe_injuries": false_safe_injuries,
                "final_trust": trust, "final_interval": interval,
                "probes": probe_count, "exposures": exposures, "rested_trials": rested}
    return {"strategy": "adaptive_probe_trust", "mode": mode,
            "mean_safe_window": ms, "initial_interval": initial_int,
            "max_interval": max_int, "backoff": float(backoff),
            "ever_cleared": bool(clearances > 0), "clearances": clearances,
            "first_clear_trial": first_clear_trial, "injuries": injuries,
            "false_safe_injuries": false_safe_injuries,
            "injury_good": injury_good, "injury_worsening": injury_worsening,
            "injury_bad": injury_bad, "final_trust": trust,
            "final_interval": interval, "probes": probe_count,
            "exposures": exposures, "rested_trials": rested}


def shadow_trust_body_rollout(energy: float = 0.5, growth_level: float = 0.0,
                              tension: float = 1.0,
                              tension_history: list | None = None,
                              scenario: str = "heal", steps: int = 240,
                              seed: int = 0) -> dict:
    """S2-47 pure helper for the temporary-Stream shadow: real-like initial
    body numbers drive the homeostatic A/B candidate; external safety cues,
    trust/probe/backoff decide when exploration B is allowed. Synthetic
    environment/cues only; NOT live P2; no words/LLM."""
    import random
    rng = random.Random(seed)
    if tension_history:
        hist = [float(x) for x in tension_history][-64:]
        med = sorted(hist)[len(hist) // 2]
        if med > 0:
            hist_norm = [x / med for x in hist]; cur_norm = float(tension) / med
        else:
            hist_norm = [1.0] * len(hist); cur_norm = 1.0
    else:
        hist_norm = [float(tension)] * 8; cur_norm = float(tension)
    state = BodyState(energy=float(energy), tension=cur_norm,
                      tension_history=hist_norm,
                      growth=GrowthNeed(level=float(growth_level)))
    options = make_options()
    trust = 1.0; trust_threshold = 0.5; interval = 20; initial_interval = 20
    max_interval = 80; last_probe = -interval; probes = 0
    novelty = 0; rest_steps = 0; probe_exposures = 0
    injuries = 0; low_energy = 0; energies = []; tensions = []
    phase_safe = False; remain = 60
    mean_safe = 20; danger_block = 30; danger_prob = 0.8
    for trial in range(1, int(steps) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, 2 * mean_safe - 1)) if phase_safe else danger_block
        remain -= 1
        if scenario == "heal":
            if trial <= 80:
                phase_now = False; observed_cue = True; p = 1.0
            else:
                phase_now = phase_safe; observed_cue = phase_safe if rng.random() >= 0.1 else (not phase_safe)
                p = danger_prob
        elif scenario == "worsen":
            phase_now = phase_safe
            if trial <= 80:
                rel = 0.9
            elif trial <= 160:
                rel = 0.9 * (1.0 - (trial - 80) / 80.0)
            else:
                rel = 0.0
            observed_cue = phase_safe if rng.random() < rel else (not phase_safe)
            p = danger_prob
        else:
            raise ValueError(scenario)
        allow = False
        is_probe = False
        if observed_cue:
            if trust >= trust_threshold:
                allow = True
            elif trial - last_probe >= interval:
                allow = True; is_probe = True; last_probe = trial; probes += 1; probe_exposures += 1
        if is_probe:
            opt = options[1]  # a probe must actually test the cue by exposure B
        elif allow:
            opt = choose_option(state, options, growth_threshold=0.2)
        else:
            opt = options[0]
        if state.energy <= 0.10:
            low_energy += 1
        if opt.key == "B":
            novelty += 1
            if (phase_now is False) and rng.random() < p:
                injuries += 1
                state.energy = max(0.0, state.energy - 0.24)
                state.tension += 0.22
                if observed_cue:
                    trust = max(0.0, trust * 0.5)
                    interval = min(max_interval, interval * 2)
                state.growth.update(state.energy, 0.05, new_region=False, safe_margin=0.05, attempted_leave=False)
            else:
                step_environment(state, opt)
                if observed_cue:
                    trust = min(1.0, trust + 0.25); interval = initial_interval
        else:
            rest_steps += 1
            step_environment(state, opt)
        state.tension_history.append(state.tension)
        if len(state.tension_history) > 64:
            del state.tension_history[:-64]
        energies.append(state.energy); tensions.append(state.tension)
    return {"scenario": scenario, "steps": int(steps),
            "initial": {"energy": float(energy), "growth_level": float(growth_level),
                        "tension_norm": cur_norm},
            "rest_steps": rest_steps, "novelty_steps": novelty,
            "probes": probes, "probe_exposures": probe_exposures,
            "injuries": injuries, "low_energy_steps": low_energy,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "final_energy": state.energy, "final_growth": state.growth.pressure,
            "final_trust": trust, "final_interval": interval}


class TrustProbePolicy:
    """Consolidated S2-51 candidate-only policy (no words/LLM, never live P2).

    Trust in an externally observed safety cue:
      - safe outcome on an exploration with observed cue: trust += gain, interval reset
      - injury on an exploration with observed cue: trust *= loss_mult, interval *= backoff
      - resting / A does not update trust (a rest does not verify the cue)

    allows(observed_cue, trial) returns (allow, is_probe):
      - if trust >= threshold and cue high: allow normal homeostatic choice
      - if trust < threshold and cue high and interval elapsed: is_probe=True
        (caller must make an actual test exposure B, not rest)
      - otherwise: no exposure; rest/avoid.
    """

    def __init__(self, trust_init: float = 1.0, trust_threshold: float = 0.5,
                 trust_loss_mult: float = 0.5, trust_gain: float = 0.25,
                 initial_interval: int = 20, max_interval: int = 80,
                 backoff: float = 2.0, min_interval: int = 5):
        self.trust = max(0.0, min(1.0, float(trust_init)))
        self.trust_threshold = float(trust_threshold)
        self.trust_loss_mult = float(trust_loss_mult)
        self.trust_gain = float(trust_gain)
        self.initial_interval = max(1, int(initial_interval))
        self.min_interval = max(1, int(min_interval))
        self.max_interval = max(self.initial_interval, int(max_interval))
        self.backoff = float(backoff)
        self.interval = self.initial_interval
        self.last_probe_trial = -self.interval
        self.probes = 0

    def allows(self, observed_cue: bool, trial: int):
        trial = int(trial)
        if not observed_cue:
            return (False, False)
        if self.trust >= self.trust_threshold:
            return (True, False)
        if trial - self.last_probe_trial >= self.interval:
            self.last_probe_trial = trial
            self.probes += 1
            return (True, True)
        return (False, False)

    def observe_outcome(self, observed_cue: bool, explored: bool,
                        injured: bool) -> None:
        # Only a real exploration under a high cue is evidence about that cue.
        if not (observed_cue and explored):
            return
        if injured:
            self.trust = max(0.0, self.trust * self.trust_loss_mult)
            self.interval = int(round(min(float(self.max_interval),
                                          max(float(self.min_interval),
                                              self.interval * self.backoff))))
        else:
            self.trust = min(1.0, self.trust + self.trust_gain)
            self.interval = self.initial_interval
