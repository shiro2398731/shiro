"""Tests for Stage II candidate registry consistency."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_registry_check import check_registry  # noqa: E402


def test_registry_files_tests_and_wiring_consistency():
    reg = json.loads((ROOT / "docs/stage_ii_candidate_registry.json").read_text(encoding="utf-8"))
    out = check_registry(reg)
    assert out["ok"] is True, out["errors"]
    names = {m["name"] for m in reg["modules"]}
    assert len(names) == len(reg["modules"]) == out["modules"]
    assert out["live_integrated"] == ["goal_guard_research", "short_loop_research"]
    assert "instinct_research" in out["isolated"]
    assert "memory_research" in out["isolated"]
    assert "dialogue_index_policy_research" in out["isolated"]
    assert "relief_efficiency_research" in out["isolated"]
    assert "goal_source_policy_research" in out["isolated"]
    print("candidate registry consistency test passed")


def test_registry_check_detects_misdeclared_live_wiring():
    reg = json.loads((ROOT / "docs/stage_ii_candidate_registry.json").read_text(encoding="utf-8"))
    bad = json.loads(json.dumps(reg))
    for m in bad["modules"]:
        if m["name"] == "instinct_research":
            m["status"] = "live_integrated"  # false claim: not imported live
    out = check_registry(bad)
    assert out["ok"] is False
    assert any(e.get("module") == "instinct_research" and e.get("error") == "live_wiring_mismatch" for e in out["errors"])
    print("candidate registry mismatch detection test passed")


if __name__ == "__main__":
    test_registry_files_tests_and_wiring_consistency()
    test_registry_check_detects_misdeclared_live_wiring()
