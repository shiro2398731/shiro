"""Stage II S2-48: trust/probe/backoff shadow driving a temporary Stream copy's real step() dynamics."""
from __future__ import annotations

import hashlib
import json
import pathlib
import pickle
import random
import shutil
import statistics
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common import persist  # noqa: E402
from src.L5_cognition.stream import HOLD, LEAVE, Stream  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_stream_dynamics_shadow_results.json"
NOISE_AMPLITUDE = 0.01  # synthetic shadow input; never written back


def load_temp_stream(live: pathlib.Path):
    tmpdir = pathlib.Path(tempfile.mkdtemp())
    tmp_l5 = tmpdir / "l5.pkl"
    shutil.copy2(live, tmp_l5)
    payload = pickle.loads(tmp_l5.read_bytes())
    stream = Stream(dim=128, seed=0)
    persist.apply_l5_payload(stream, payload)
    stream.landscape.set_noise_amplitude(NOISE_AMPLITUDE)
    stream.force_action = None
    return stream


def run_shadow(stream: Stream, scenario: str, steps: int = 240, seed: int = 0) -> dict:
    rng = random.Random(seed)
    trust = 1.0; trust_threshold = 0.5; interval = 20; initial_interval = 20
    max_interval = 80; last_probe = -interval; probes = 0
    hold_steps = 0; leave_steps = 0; injuries = 0; low_energy = 0
    energies = []; tensions = []; growths = []
    phase_safe = False; remain = 60; mean_safe = 20; danger_block = 30; danger_prob = 0.8
    for trial in range(1, int(steps) + 1):
        if remain <= 0:
            phase_safe = not phase_safe
            remain = rng.randint(1, max(1, 2 * mean_safe - 1)) if phase_safe else danger_block
        remain -= 1
        if scenario == "heal":
            if trial <= 80:
                phase_now = False; observed_cue = True
            else:
                phase_now = phase_safe; observed_cue = phase_safe if rng.random() >= 0.1 else (not phase_safe)
        elif scenario == "worsen":
            phase_now = phase_safe
            if trial <= 80: rel = 0.9
            elif trial <= 160: rel = 0.9 * (1.0 - (trial - 80) / 80.0)
            else: rel = 0.0
            observed_cue = phase_safe if rng.random() < rel else (not phase_safe)
        else:
            raise ValueError(scenario)
        allow = False; is_probe = False
        if observed_cue:
            if trust >= trust_threshold:
                allow = True
            elif trial - last_probe >= interval:
                allow = True; is_probe = True; last_probe = trial; probes += 1
        # candidate homeostatic gate reads the temporary Stream's real body values
        tension_now = float(getattr(stream, "_tension_now", 0.0))
        th = list(getattr(stream, "_tension_history", []) or [])
        if tension_now <= 0.0 and th:
            tension_now = float(th[-1])
        med = sorted(float(x) for x in th)[len(th) // 2] if th else tension_now
        energy = float(stream.energy)
        growth_pressure = float(stream.growth.pressure)
        if is_probe:
            action = LEAVE
        elif allow:
            safe_energy = energy > 0.10
            tension_high = med > 0 and tension_now > med
            if safe_energy and (not tension_high) and growth_pressure > 0.20:
                action = LEAVE
            else:
                action = HOLD
        else:
            action = HOLD
        stream.force_action = int(action)
        stream.step()
        chosen_leave = int(getattr(stream, "_action", action)) == int(LEAVE)
        if chosen_leave:
            leave_steps += 1
            if phase_now is False and rng.random() < danger_prob:
                injuries += 1
                if observed_cue:
                    trust = max(0.0, trust * 0.5)
                    interval = min(max_interval, interval * 2)
            else:
                if observed_cue:
                    trust = min(1.0, trust + 0.25); interval = initial_interval
        else:
            hold_steps += 1
        # read post-step real body values (no write-back/save)
        energy = float(stream.energy)
        if energy <= 0.10:
            low_energy += 1
        energies.append(energy)
        tensions.append(float(getattr(stream, "_tension_now", 0.0)))
        growths.append(float(stream.growth.pressure))
    return {"scenario": scenario, "steps": int(steps),
            "hold_steps": hold_steps, "leave_steps": leave_steps,
            "probes": probes, "injuries": injuries, "low_energy_steps": low_energy,
            "initial_energy": None,
            "mean_energy": statistics.mean(energies) if energies else None,
            "min_energy": min(energies) if energies else None,
            "final_energy": float(stream.energy),
            "mean_tension": statistics.mean(tensions) if tensions else None,
            "final_tension": float(getattr(stream, "_tension_now", 0.0)),
            "mean_growth": statistics.mean(growths) if growths else None,
            "final_growth": float(stream.growth.pressure),
            "final_trust": trust, "final_interval": interval}


def main():
    live = ROOT / "data/state/l5.pkl"
    before = hashlib.sha256(live.read_bytes()).hexdigest()
    out = {"note": "Shadow only: temporary Stream copy, synthetic noise amplitude 0.01 and synthetic cue/injury scenarios; real Stream.step dynamics in memory; NOT live P2 evidence; no save/bus/LLM.",
           "noise_amplitude_synthetic": NOISE_AMPLITUDE,
           "live_l5_sha256_before": before, "scenarios": []}
    for scenario in ("heal", "worsen"):
        stream = load_temp_stream(live)
        init = {"energy": float(stream.energy),
                "growth": float(stream.growth.pressure),
                "tension": float(getattr(stream, "_tension_now", 0.0)),
                "history_n": len(getattr(stream, "_tension_history", []) or []),
                "flags": {"use_metabolism": bool(getattr(stream, "use_metabolism", False)),
                          "use_growth_drive": bool(getattr(stream, "use_growth_drive", False))}}
        r = run_shadow(stream, scenario, 240, 0)
        r["initial"] = init
        out["scenarios"].append(r)
    out["live_l5_sha256_after"] = hashlib.sha256(live.read_bytes()).hexdigest()
    out["live_l5_unchanged"] = out["live_l5_sha256_before"] == out["live_l5_sha256_after"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
