"""Read-only P2 health check.

Usage:
    python tools/p2_health.py [--max-age 90]
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
STATUS = ROOT / "data/state/dialogue_status.json"


def module_report() -> dict:
    try:
        from src.L5_cognition import language_modules as lm
        from src.L5_cognition import task_modules as tm
        from src.L5_cognition.task_service import health as service_health
        lang = lm.list_modules()
        cap = tm.capacity()
        svc = service_health()
        return {"language": lang, "tasks": cap, "service": svc,
                "ok": all(m.get("ok") for m in lang)
                and cap["remaining_bytes"] >= 0 and svc.get("ok", False)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check(age_s: float, max_age_s: float = 90.0) -> dict:
    return {
        "ok": age_s <= max_age_s,
        "age_s": round(age_s, 1),
        "max_age_s": max_age_s,
        "reason": "" if age_s <= max_age_s else "status_stale",
    }


def main() -> int:
    max_age = 90.0
    if "--max-age" in sys.argv:
        idx = sys.argv.index("--max-age")
        max_age = float(sys.argv[idx + 1])
    if not STATUS.exists():
        print(json.dumps({"ok": False, "reason": "no_status"}))
        return 1
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    report = check(time.time() - STATUS.stat().st_mtime, max_age)
    report.update({
        "build": status.get("build"),
        "project": (status.get("project") or {}).get("text", ""),
        "gate": (status.get("project_gate") or {}).get("reason", ""),
        "blocked": status.get("goal_next_blocked", ""),
        "active": status.get("active_goal_text", ""),
        "source": status.get("active_goal_source", ""),
        "goal_total": status.get("goal_total"),
        "goal_idle_s": status.get("goal_idle_s"),
        "errors": status.get("output_errors"),
    })
    mods = module_report()
    report["modules"] = mods
    report["modules_ok"] = mods.get("ok", False)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
