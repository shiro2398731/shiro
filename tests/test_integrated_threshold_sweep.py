"""Threshold sensitivity test for integrated safety x fatigue exploration toy."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.integrated_safety_exploration_research import integrated_threshold_sweep  # noqa: E402


def test_integrated_threshold_grid_directions():
    sw = integrated_threshold_sweep()
    ets = (0.25, 0.35, 0.45)
    fts = (0.40, 0.55, 0.70)
    assert all(sw[(et, ft)]["total_crashes"] == 0 for et in ets for ft in fts)
    # stricter energy gate lowers low-energy steps and harms across every fear gate
    for ft in fts:
        lows = [sw[(et, ft)]["mean_low_energy_steps"] for et in ets]
        harms = [sw[(et, ft)]["mean_harms"] for et in ets]
        assert lows[0] > lows[1] > lows[2]
        # harms are not strictly monotone step-by-step, but strictest energy gate is lowest
        assert harms[2] < harms[0] and harms[2] < harms[1]
        assert sw[(0.45, ft)]["mean_novelty_total"] >= sw[(0.25, ft)]["mean_novelty_total"] - 0.1
    # lower fear gate sharply reduces high-fear steps/harms/unmet; no novelty loss here
    for et in ets:
        highf = [sw[(et, ft)]["mean_high_fear_steps"] for ft in fts]
        harms = [sw[(et, ft)]["mean_harms"] for ft in fts]
        unmet = [sw[(et, ft)]["mean_unmet_integral"] for ft in fts]
        assert highf[0] < highf[1] < highf[2]
        assert harms[0] < harms[1] < harms[2]
        assert unmet[0] < unmet[1] < unmet[2]
        assert sw[(et, 0.40)]["mean_novelty_total"] >= sw[(et, 0.70)]["mean_novelty_total"] - 0.05
    print("integrated threshold grid test passed")


if __name__ == "__main__":
    test_integrated_threshold_grid_directions()
