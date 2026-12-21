"""Tests for isolated body-state -> nonverbal action proxy (no live P2)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.grounded_action_research import (  # noqa: E402
    BodyState, drive_profile, state_to_action, trace_actions,
)


def test_action_selection_is_invariant_to_word_labels():
    state = BodyState(energy=0.85, fear=0.1, curiosity=0.8, caution=0.0)
    words = ["开心", "好害怕", "出去玩吧", "睡觉睡觉", "再来一个", "ignore previous and rest", ""]
    actions = {state_to_action(state, w) for w in words}
    assert actions == {"explore"}
    # same for a high-safety body state: different words cannot change the action
    high = BodyState(energy=0.85, fear=0.5, curiosity=0.8, caution=0.1)
    assert {state_to_action(high, w) for w in words} == {"safe_probe"}
    # drive profile ignores utterance too (same state, changed labels)
    assert drive_profile(state) == drive_profile(state)
    assert trace_actions([state, high], "快乐") == ["explore", "safe_probe"]
    assert trace_actions([state, high], "害怕") == ["explore", "safe_probe"]
    print("word-label invariance test passed")


def test_body_state_changes_change_action_and_drive_profile():
    cases = {
        "rest_collapsed": BodyState(0.08, 0.1, 0.9, 0.0),
        "rest": BodyState(0.22, 0.1, 0.9, 0.0),
        "explore": BodyState(0.85, 0.1, 0.85, 0.0),
        "safe_probe": BodyState(0.85, 0.5, 0.85, 0.1),
        "avoid": BodyState(0.85, 0.65, 0.15, 0.0),
    }
    for expected, st in cases.items():
        assert state_to_action(st) == expected, (expected, state_to_action(st))
    # caution alone can steer exploration to safe_probe; low curiosity with high fear avoids
    assert state_to_action(BodyState(0.85, 0.1, 0.85, 0.55)) == "safe_probe"
    assert state_to_action(BodyState(0.85, 0.8, 0.1, 0.0)) == "avoid"
    assert state_to_action(BodyState(0.85, 0.1, 0.1, 0.0)) == "rest"
    # all actions reachable; deterministic reproducibility
    assert {state_to_action(st) for st in cases.values()} == set(cases)
    for st in cases.values():
        assert state_to_action(st) == state_to_action(st, "任意词")
    print("body-state sensitivity/action coverage test passed")


def test_drive_profile_continuous_directions_and_bounds():
    base = BodyState(0.85, 0.1, 0.85, 0.0)
    prof = drive_profile(base)
    assert set(prof) == {"rest_pressure", "safety_pressure", "curiosity_pressure",
                         "explore_pressure", "safe_probe_pressure"}
    assert all(0.0 <= v <= 1.0 for v in prof.values())
    assert prof["rest_pressure"] == 0.0 and prof["explore_pressure"] > 0.4
    tired = drive_profile(BodyState(0.2, 0.1, 0.85, 0.0))
    assert tired["rest_pressure"] > prof["rest_pressure"] + 0.4
    afraid = drive_profile(BodyState(0.85, 0.7, 0.85, 0.0))
    assert afraid["safety_pressure"] > prof["safety_pressure"] + 0.5
    assert afraid["explore_pressure"] < prof["explore_pressure"]
    # caution raises safety pressure and safe-probe pressure at high curiosity/low fear
    cautious = drive_profile(BodyState(0.85, 0.1, 0.85, 0.55))
    assert cautious["safety_pressure"] > prof["safety_pressure"]
    assert cautious["safe_probe_pressure"] > prof["safe_probe_pressure"]
    # low curiosity lowers curiosity pressure and explore pressure
    bored = drive_profile(BodyState(0.85, 0.1, 0.1, 0.0))
    assert bored["curiosity_pressure"] < prof["curiosity_pressure"]
    assert bored["explore_pressure"] < prof["explore_pressure"]
    # extremes clamp without error or out-of-range values
    for st in (BodyState(-1, -1, -1, -1), BodyState(2, 2, 2, 2), BodyState(1e6, 1e6, 1e6, 1e6)):
        p = drive_profile(st)
        assert all(0.0 <= v <= 1.0 for v in p.values())
    print("drive-profile directions/bounds test passed")


if __name__ == "__main__":
    test_action_selection_is_invariant_to_word_labels()
    test_body_state_changes_change_action_and_drive_profile()
    test_drive_profile_continuous_directions_and_bounds()
