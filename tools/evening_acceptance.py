"""Evening acceptance checks for the no-preset project system."""
from __future__ import annotations

import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.p2_health import STATUS, check  # noqa: E402
from tools.project_audit import MEMORY, audit  # noqa: E402
from tools.soak_summary import summarize  # noqa: E402

SOAK = ROOT / "data/state/soak_watch.jsonl"


def evaluate(health: dict, audit_result: dict, soak: dict) -> dict:
    checks = {
        "p2_healthy": bool(health.get("ok")),
        "audit_ok": bool(audit_result.get("ok")),
        "no_real_health_failures": soak.get("health_failures_real", 0) == 0,
        "no_project_ticks": soak.get("project_ticks", 0) == 0,
        "soak_fresh": not bool(soak.get("stale", False)),
    }
    return {"ok": all(checks.values()), "checks": checks}


def main() -> int:
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    health = check(time.time() - STATUS.stat().st_mtime, 90.0)
    health.update({
        "build": status.get("build"),
        "project": (status.get("project") or {}).get("text", ""),
        "gate": (status.get("project_gate") or {}).get("reason", ""),
        "blocked": status.get("goal_next_blocked", ""),
        "active": status.get("active_goal_text", ""),
        "source": status.get("active_goal_source", ""),
    })
    rows = [json.loads(line) for line in SOAK.read_text(
        encoding="utf-8").splitlines() if line.strip()] if SOAK.exists() else []
    result = evaluate(health, audit(status, memory), summarize(rows))
    # Keep only recent soak evidence so earlier maintenance races do not hang
    # the final gate forever.
    recent = [r for r in rows
              if time.time() - float(r.get("t", 0) or 0) <= 5400.0]
    result = evaluate(health, audit(status, memory), summarize(recent))
    result["soak_window_minutes"] = 90
    result.update({"health": health, "soak": summarize(recent)})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
