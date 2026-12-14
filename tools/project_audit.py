"""Read-only audit of project provenance consistency."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATUS = ROOT / "data/state/dialogue_status.json"
MEMORY = ROOT / "data/state/dialogue_memory.json"
ALLOWED = ("input", "concern", "self")


def audit(status: dict, memory: dict) -> dict:
    project = dict(status.get("project") or {})
    gate = dict(status.get("project_gate") or {})
    active = str(status.get("active_goal_text", ""))
    active_source = str(status.get("active_goal_source", ""))
    preset = set(memory.get("preset_themes") or [])
    errors = []
    warnings = []
    if project:
        source = str(project.get("source", ""))
        if source not in ALLOWED:
            errors.append(f"project source not allowed: {source!r}")
        if str(project.get("text", "")) in preset:
            errors.append("project text is a preset theme")
    if gate.get("reason") == "created" and not project:
        errors.append("gate says created but project is empty")
    selection = dict(status.get("goal_selection") or {})
    blocked = str(status.get("goal_next_blocked", ""))
    if blocked == "no_clean_theme" and selection.get("chosen"):
        errors.append("no_clean_theme but a candidate was chosen")
    if active and blocked:
        errors.append("active goal with non-empty blocked reason")
    if not active:
        warnings.append("no active goal")
    elif not active_source:
        warnings.append("active goal has no source")
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "project": project.get("text", ""),
        "project_source": project.get("source", ""),
        "gate_reason": gate.get("reason", ""),
        "active_source": active_source,
        "goal_blocked": blocked,
        "goal_selection": selection.get("chosen", ""),
    }


def main() -> int:
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    report = audit(status, memory)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
