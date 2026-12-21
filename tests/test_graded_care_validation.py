"""Tests for fresh 100-seed graded-probability care validation (toy only)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_graded_care_validation import run_graded_care_validation  # noqa: E402


def test_fresh_100_seed_graded_care_continuous_tradeoff_both_starts():
    out = run_graded_care_validation()
    levels = ["0.0", "0.2", "0.4", "0.49", "0.5", "0.6", "0.8", "1.0"]
    for label in ("default", "initial_fear_070"):
        row = out[label]
        for d in row.values():
            assert d["total_crashes"] == 0 and d["mean_low_energy_steps"] == 0
        for key, direction in (("mean_novelty", -1), ("mean_harms", 1), ("mean_cares", 1),
                               ("mean_safe_probes", -1), ("mean_explores", 1), ("mean_rests", 1)):
            vals = [row[x][key] for x in levels]
            if direction > 0:
                assert all(b > a for a, b in zip(vals, vals[1:])), (label, key, vals)
            else:
                assert all(b < a for a, b in zip(vals, vals[1:])), (label, key, vals)
    f70 = out["initial_fear_070"]
    for key in ("mean_high_fear_steps", "mean_unmet"):
        vals = [f70[x][key] for x in levels]
        assert all(b < a for a, b in zip(vals, vals[1:])), (key, vals)
    assert f70["0.0"]["mean_high_fear_steps"] > 10 and f70["1.0"]["mean_high_fear_steps"] < 1
    assert f70["0.0"]["mean_unmet"] > 0.6 and f70["1.0"]["mean_unmet"] < 0.05
    # no cliff at .49/.50 on fresh 100 seeds
    for label in ("default", "initial_fear_070"):
        a, b = out[label]["0.49"], out[label]["0.5"]
        assert abs(a["mean_harms"] - b["mean_harms"]) < 1
        assert abs(a["mean_novelty"] - b["mean_novelty"]) < 0.2
        assert abs(a["mean_cares"] - b["mean_cares"]) < 10
    print("fresh 100-seed graded care trade-off test passed")


if __name__ == "__main__":
    test_fresh_100_seed_graded_care_continuous_tradeoff_both_starts()
