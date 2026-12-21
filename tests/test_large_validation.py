"""Tests for fresh 100-seed (1000-1099) validation with 95% CIs."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_large_validation import ci_summary, run_large  # noqa: E402


def test_large_fresh_seed_exploration_and_need_directions():
    h = run_large()
    e = h["exploration"]
    assert e["always_explore"]["crashes"]["mean"] > 10
    assert e["energy_only"]["crashes"]["mean"] == 0
    assert e["curiosity_only"]["crashes"]["mean"] > 1
    assert e["fatigue_satiety"]["crashes"]["mean"] == 0
    # CI separation: fatigue+satiety low-energy upper CI below both single guards' lower CI
    assert e["fatigue_satiety"]["low_energy_steps"]["ci95_high"] < e["energy_only"]["low_energy_steps"]["ci95_low"]
    assert e["fatigue_satiety"]["low_energy_steps"]["ci95_high"] < e["curiosity_only"]["low_energy_steps"]["ci95_low"]
    assert e["fatigue_satiety"]["final_energy"]["mean"] >= 0.9
    assert e["energy_only"]["final_energy"]["mean"] < 0.5
    n = h["need_base"]
    assert n["urgency"]["tension"]["ci95_high"] < n["fixed"]["tension"]["ci95_low"]
    assert n["adaptive_ratio"]["tension"]["ci95_high"] < n["fixed"]["tension"]["ci95_low"]
    assert n["urgency"]["unmet_integral"]["mean"] < n["fixed"]["unmet_integral"]["mean"]
    assert n["urgency"]["low_energy_steps"]["mean"] < 0.5
    assert n["fixed"]["crashes"]["mean"] == 0 and n["urgency"]["crashes"]["mean"] == 0
    print("large fresh-seed exploration/need directions test passed")


def test_large_fresh_seed_relief_reversals_and_ci_function():
    h = run_large()
    r = h["relief"]
    assert r["static_A"]["light_uses"]["mean"] > 3 * r["static_A"]["heavy_uses"]["mean"]
    assert r["static_B"]["heavy_uses"]["mean"] > 3 * r["static_B"]["light_uses"]["mean"]
    ab = r["A_to_B"]
    ba = r["B_to_A"]
    assert ab["light_early"]["mean"] > ab["heavy_early"]["mean"]
    assert ab["heavy_late"]["mean"] > 3 * ab["light_late"]["mean"]
    assert ba["heavy_early"]["mean"] > ba["light_early"]["mean"]
    assert ba["light_late"]["mean"] > 3 * ba["heavy_late"]["mean"]
    for name in ("static_A", "static_B", "A_to_B", "B_to_A"):
        m = r[name]
        assert m["crashes"]["mean"] == 0
        assert m["low_energy_steps"]["mean"] < 0.1
        assert m["energy"]["mean"] > 0.95
        assert m["tension"]["mean"] < 0.3
    s = ci_summary([1, 2, 3, 4])
    assert s["n"] == 4 and s["mean"] == 2.5 and s["ci95_low"] <= s["mean"] <= s["ci95_high"]
    print("large fresh-seed relief reversal/CI test passed")


if __name__ == "__main__":
    test_large_fresh_seed_exploration_and_need_directions()
    test_large_fresh_seed_relief_reversals_and_ci_function()
