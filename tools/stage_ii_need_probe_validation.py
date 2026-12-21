"""Fresh 100-seed validation of selected need-probe configs for value-aware mix (toy only)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import summarize_safety_exploration  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_need_probe_validation.json"
BASE = dict(p_harm=0.45, safe_novelty=0.02, caution_safe_decay=0.003, safe_value_threshold=0.06)
CONFIGS = {
    "recover": ("adaptive_gate_recover", {}),
    "mix_p3_c85": ("adaptive_gate_value_aware_mix", dict(mix_period=3, mix_curiosity_threshold=0.85)),
    "mix_p5_c4": ("adaptive_gate_value_aware_mix", dict(mix_period=5, mix_curiosity_threshold=0.40)),
    "mix_p8_c6": ("adaptive_gate_value_aware_mix", dict(mix_period=8, mix_curiosity_threshold=0.60)),
    "mix_p8_c9": ("adaptive_gate_value_aware_mix", dict(mix_period=8, mix_curiosity_threshold=0.90)),
}


def run_need_probe_validation(seeds=range(1000, 1100)) -> dict:
    seeds = list(seeds)
    out = {"note": "Fresh seeds 1000-1099; isolated integrated safety/fatigue toy, low safe value .02; no live P2/LLM.",
           "seeds": seeds, "configs": {}}
    for name, (policy, extra) in CONFIGS.items():
        out["configs"][name] = summarize_safety_exploration(policy, seeds=seeds, **BASE, **extra)
    return out


def main():
    out = run_need_probe_validation()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, d in out["configs"].items():
        print(name, "nov", round(d["mean_novelty_total"], 3), "highF", round(d["mean_high_fear_steps"], 2),
              "harms", round(d["mean_harms"], 2), "unmet", round(d["mean_unmet_integral"], 3),
              "lowE", round(d["mean_low_energy_steps"], 2), "risky", round(d["mean_risky_explores"], 2),
              "safe", round(d["mean_safe_explores"], 2), "caution", round(d["mean_caution"], 3),
              "crash", d["total_crashes"])


if __name__ == "__main__":
    main()
