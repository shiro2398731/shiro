"""Stage II S2-69: READ-ONLY maintenance preflight (no P2 kill/restart/cleanup/hold changes)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_maintenance_preflight.json"


def run_json(script: str):
    r = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"error": "parse_failed", "returncode": r.returncode, "stdout_tail": r.stdout[-400:], "stderr_tail": r.stderr[-400:]}


def main():
    res = run_json("tools/stage_ii_resource_observe.py")
    ks = run_json("tools/stage_ii_keeper_status.py")
    backups = sorted((ROOT / "data/experiments").glob("p2_watch_backup_*/manifest.json"))
    backup_info = []
    for b in backups:
        try:
            m = json.loads(b.read_text(encoding="utf-8"))
            checks = []
            for item in m.get("files", []):
                if item.get("copied") and item.get("copy"):
                    cp = ROOT / item["copy"]
                    ok = cp.exists() and hashlib.sha256(cp.read_bytes()).hexdigest() == item.get("copy_sha256")
                    checks.append({"copy": item["copy"], "exists_and_hash_ok": ok})
            backup_info.append({"manifest": str(b.relative_to(ROOT)), "checks": checks})
        except Exception as e:
            backup_info.append({"manifest": str(b.relative_to(ROOT)), "error": str(e)})
    out = {"note": "READ-ONLY preflight; does NOT kill/restart/P2/edit/hold/cleanup. Any maintenance requires explicit mom authorization.",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "resource_observation": res, "keeper_status": ks, "backup_snapshots": backup_info,
           "preflight_checks": {
               "p2_instance_pid_seen": [p for p in res.get("relevant_processes", []) if "process_2_mind" in p.get("cmd", "") and p.get("working_set_gb", 0) > 0.1],
               "keeper_hold_exists": ks.get("keeper_hold_exists"),
               "disk_free_gb": res.get("disk_free_gb"),
               "os_memory": res.get("os_memory"),
               "p2_health": res.get("p2_health"),
               "dialogue_memory": res.get("dialogue_memory")},
           "proposed_authorized_steps_if_mom_approves": [
               "1) freeze/read snapshot: confirm keeper.hold exists / understand hold and restore; do not create hold without approval",
               "2) backup current small state + verify manifest hashes; plan space for archive/index/full state before any cleanup",
               "3) controlled maintenance: pause/stop or code-patch only inside authorized window; no deletion without separate approval",
               "4) inspect active goal/recalls/evicted/index writes after restart; observe health/WS/last_output for recovery",
               "5) only after recovery consider short-loop candidate logging-only pilot / index throttle candidate / archive rotation; review+tests+backup+rollback required"],
           "not_authorized_not_done": ["kill/restart P2", "create/delete keeper.hold", "edit dialogue.py/live code",
                                        "change active goal/memory", "delete/rotate archive/logs/backups", "rebuild archive index",
                                        "wire short-loop guard or throttle candidate into live P2"]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
