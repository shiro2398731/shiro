"""Project provenance audit tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.project_audit import audit  # noqa: E402


def test_audit_flags_unsourced_project():
    r = audit(
        {"project": {"text": "晨跑", "source": ""},
         "project_gate": {}, "active_goal_text": "", "active_goal_source": ""},
        {"preset_themes": []})
    assert r["ok"] is False
    assert any("source not allowed" in e for e in r["errors"])
    print("       audit flags unsourced project")


def test_audit_accepts_input_project():
    r = audit(
        {"project": {"text": "晨跑", "source": "input"},
         "project_gate": {"reason": "created"},
         "active_goal_text": "晨跑", "active_goal_source": "self"},
        {"preset_themes": []})
    assert r["ok"] is True
    print("       audit accepts input project")


def test_audit_flags_contradictory_goal_state():
    r = audit(
        {"project": {}, "project_gate": {},
         "active_goal_text": "晨跑", "active_goal_source": "recall",
         "goal_next_blocked": "no_clean_theme",
         "goal_selection": {"chosen": "晨跑"}},
        {"preset_themes": []})
    assert r["ok"] is False
    assert any("no_clean_theme" in e for e in r["errors"])
    assert any("active goal" in e for e in r["errors"])
    print("       audit flags contradictory goal state")


if __name__ == "__main__":
    test_audit_flags_unsourced_project()
    test_audit_accepts_input_project()
    test_audit_flags_contradictory_goal_state()
    print("\n3/3 passed")
