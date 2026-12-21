"""Holdout-seed (100-119) directional validation of key Stage II toy findings."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_holdout_validation import run_holdout  # noqa: E402


def test_holdout_exploration_and_relief_directions_replicate():
    h = run_holdout()
    e = h["exploration"]
    assert e["always_explore"]["total_crashes"] > 0 and e["always_explore"]["mean_low_energy_steps"] > 200
    assert e["energy_only"]["total_crashes"] == 0 and e["energy_only"]["mean_low_energy_steps"] > 5
    assert e["curiosity_only"]["total_crashes"] > 0
    assert e["fatigue_satiety"]["total_crashes"] == 0
    assert e["fatigue_satiety"]["mean_low_energy_steps"] < min(e["energy_only"]["mean_low_energy_steps"], e["curiosity_only"]["mean_low_energy_steps"])
    assert e["fatigue_satiety"]["mean_explores"] > 50 and e["fatigue_satiety"]["mean_final_energy"] >= 0.9
    r = h["relief"]
    assert r["static_A"]["mean_light_uses"] > 70 and r["static_A"]["mean_eff_light"] > r["static_A"]["mean_eff_heavy"]
    assert r["static_B"]["mean_heavy_uses"] > 50 and r["static_B"]["mean_eff_heavy"] > r["static_B"]["mean_eff_light"]
    assert r["A_to_B"]["mean_heavy_early"] < r["A_to_B"]["mean_light_early"]
    assert r["A_to_B"]["mean_heavy_late"] > 3 * r["A_to_B"]["mean_light_late"]
    assert r["B_to_A"]["mean_heavy_early"] > r["B_to_A"]["mean_light_early"]
    assert r["B_to_A"]["mean_light_late"] > 3 * r["B_to_A"]["mean_heavy_late"]
    assert r["B_to_A"]["mean_eff_light"] > r["B_to_A"]["mean_eff_heavy"]
    for k in ("static_A", "static_B", "A_to_B", "B_to_A"):
        assert r[k]["total_crashes"] == 0
    print("holdout exploration/relief directional replication passed")


def test_holdout_need_priority_and_harsh_ablation_limits():
    h = run_holdout()
    n = h["need_base"]
    assert n["urgency"]["mean_tension"] < n["fixed"]["mean_tension"]
    assert n["urgency"]["mean_unmet_integral"] < n["fixed"]["mean_unmet_integral"]
    assert n["adaptive_ratio"]["mean_tension"] < n["fixed"]["mean_tension"]
    assert n["urgency"]["mean_low_energy_steps"] > 0  # small tradeoff replicates
    a = h["harsh_ablation"]
    u = a["urgency"]
    # stronger soothe / more rest relief / slower drift replicated improvements
    assert a["stronger_soothe"]["mean_tension"] < u["mean_tension"]
    assert a["stronger_soothe"]["mean_low_energy_steps"] < u["mean_low_energy_steps"]
    assert a["rest_more_relief"]["mean_tension"] < u["mean_tension"]
    assert a["rest_more_relief"]["mean_low_energy_steps"] < u["mean_low_energy_steps"]
    assert a["slower_drift"]["mean_low_energy_steps"] < u["mean_low_energy_steps"]
    # seed-sensitive magnitudes: cheaper_soothe still helps but less than first set;
    # cheap+rest combo is not additive on holdout (does NOT outperform rest alone)
    assert a["cheaper_soothe"]["mean_low_energy_steps"] < u["mean_low_energy_steps"]
    assert a["cheap_plus_rest_relief"]["mean_low_energy_steps"] >= a["rest_more_relief"]["mean_low_energy_steps"] - 0.01
    for k, v in a.items():
        if k == "cheaper_soothe":
            continue
        assert v["total_crashes"] == 0
    print("holdout need-priority/ablation limits test passed")


if __name__ == "__main__":
    test_holdout_exploration_and_relief_directions_replicate()
    test_holdout_need_priority_and_harsh_ablation_limits()
