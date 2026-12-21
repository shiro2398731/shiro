"""Read-only post-repair invariant audit for quiet P2 baseline (2026-12-21).

No live modifications. The expected baseline values describe the state right
after the authorized maintenance while nobody has sent new real input; a real
user message may legitimately change them and the audit reports 'attention'
instead of mutating anything.
"""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_postrepair_audit.json"
BASE = {"recalls": 0, "archive_recalls": 0, "evicted": 1158, "memory_reinforcements": 1653,
        "max_turns": 4, "index_max_bytes": 1024, "archive_bytes": 5290979296}


def audit_snapshot(status: dict, memory: dict, index_bytes: int, archive_bytes: int,
                   health: dict, ws_gb=None, os_free_gb=None, disk_free_gb=None,
                   baseline=None) -> dict:
    b = dict(BASE); b.update(baseline or {})
    critical = []; warnings = []
    if not health.get("ok") or health.get("errors", 0) != 0 or health.get("modules_ok") is False:
        critical.append("health_not_clean")
    if str(status.get("active_goal_text", "")) or str(status.get("active_goal_source", "")):
        critical.append("active_goal_present")
    if status.get("goal_next_blocked") != "memory_goal_fallback_disabled":
        critical.append("goal_fallback_guard_missing")
    if int(status.get("recalls", 0) or 0) != int(b["recalls"]) or int(status.get("archive_recalls", 0) or 0) != int(b["archive_recalls"]):
        critical.append("recall_counter_changed")
    if int(status.get("evicted", 0) or 0) != int(b["evicted"]):
        critical.append("evicted_counter_changed")
    if int(status.get("memory_reinforcements", 0) or 0) != int(b["memory_reinforcements"]):
        critical.append("reinforcements_changed")
    if str(status.get("last_output", "")) or str(status.get("last_recall", "")):
        critical.append("unexpected_last_output_or_recall")
    if status.get("last_candidate") not in (None, ""):
        critical.append("unexpected_last_candidate")
    if len(memory.get("turns", [])) > int(b["max_turns"]):
        critical.append("turns_exceeded_quiet_baseline")
    if memory.get("active_goal"):
        critical.append("memory_active_goal_present")
    if memory.get("goal_history"):
        critical.append("goal_history_nonempty")
    if str(memory.get("last_output", "")) != "":
        critical.append("memory_last_output_nonempty")
    if int(index_bytes) > int(b["index_max_bytes"]):
        critical.append("archive_index_grew_from_clean_marker")
    if int(archive_bytes) != int(b["archive_bytes"]):
        critical.append("archive_size_changed")
    if ws_gb is not None and os_free_gb is not None:
        if float(ws_gb) >= 16.0 or float(os_free_gb) <= 4.0:
            critical.append("resource_critical")
        elif float(ws_gb) >= 10.0 or float(os_free_gb) <= 8.0:
            warnings.append("resource_warning")
    if disk_free_gb is not None and float(disk_free_gb) < 5.0:
        warnings.append("disk_free_low")
    return {"ok": not critical, "critical": critical, "warnings": warnings,
            "baseline": b, "note": "Read-only audit of quiet-maintenance baseline; real new user input may legitimately change counters/turns."}


def main():
    status = json.loads((ROOT / "data/state/dialogue_status.json").read_text(encoding="utf-8"))
    memory = json.loads((ROOT / "data/state/dialogue_memory.json").read_text(encoding="utf-8"))
    idx = ROOT / "data/state/dialogue_archive_index.json"
    arch = ROOT / "data/state/dialogue_archive.jsonl"
    health = json.loads((ROOT / "data/experiments/stage_ii_resource_observe.json").read_text(encoding="utf-8")).get("p2_health", {})
    obs = json.loads((ROOT / "data/experiments/stage_ii_resource_observe.json").read_text(encoding="utf-8"))
    ws = (obs.get("alert") or {}).get("p2_ws_gb")
    osf = (obs.get("alert") or {}).get("os_free_gb")
    disk = obs.get("disk_free_gb")
    out = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           **audit_snapshot(status, memory, idx.stat().st_size, arch.stat().st_size, health,
                            ws, osf, disk),
           "actual": {"ws_gb": ws, "os_free_gb": osf, "disk_free_gb": disk,
                      "index_bytes": idx.stat().st_size, "archive_bytes": arch.stat().st_size,
                      "turns": len(memory.get("turns", [])), "evicted": memory.get("evicted"),
                      "active_goal": status.get("active_goal_text"), "recalls": status.get("recalls"),
                      "last_output": status.get("last_output")}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
