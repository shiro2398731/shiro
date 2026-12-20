"""Stage II S2-60: read-only observation of live P2 resource/health + dialogue artifacts (no changes)."""
from __future__ import annotations

import datetime
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_resource_observe.json"


def compute_alert(p2_ws_gb, os_free_gb, health_ok):
    """Read-only alert classification for P2 resource observation."""
    reasons = []
    if not health_ok:
        reasons.append("p2_health_not_ok")
    if p2_ws_gb is not None and p2_ws_gb >= 16.0:
        reasons.append("p2_ws>=16GB")
    if os_free_gb is not None and os_free_gb <= 4.0:
        reasons.append("os_free<=4GB")
    level = "critical" if reasons else "green"
    if level != "critical":
        if (p2_ws_gb is not None and p2_ws_gb >= 10.0) or (os_free_gb is not None and os_free_gb <= 8.0):
            level = "warning"; reasons.append("p2_ws>=10GB_or_os_free<=8GB")
    return {"level": level, "p2_ws_gb": p2_ws_gb, "os_free_gb": os_free_gb,
            "health_ok": bool(health_ok), "reasons": reasons,
            "thresholds": {"warning": "ws>=10GB or osfree<=8GB",
                           "critical": "ws>=16GB or osfree<=4GB or health not ok"}}


def watch_summary(out: dict) -> dict:
    """Compact structured row for the read-only watch time series."""
    st = out.get("dialogue_status") or {}
    return {"time": out.get("time"),
            "alert": (out.get("alert") or {}).get("level"),
            "reasons": (out.get("alert") or {}).get("reasons", []),
            "p2_ws_gb": (out.get("alert") or {}).get("p2_ws_gb"),
            "os_free_gb": (out.get("alert") or {}).get("os_free_gb"),
            "health_ok": (out.get("p2_health") or {}).get("ok"),
            "modules_ok": (out.get("p2_health") or {}).get("modules_ok"),
            "active_goal_text": st.get("active_goal_text"),
            "active_goal_source": st.get("active_goal_source"),
            "goal_idle_s": st.get("goal_idle_s"), "goal_total": st.get("goal_total"),
            "goal_sources_window": st.get("goal_sources_window"),
            "recalls": st.get("recalls"), "archive_recalls": st.get("archive_recalls"),
            "memory_reinforcements": st.get("memory_reinforcements"),
            "evicted": st.get("evicted"), "last_output": (st.get("last_output") or "")[:120],
            "last_candidate": st.get("last_candidate"), "last_source": st.get("last_source"),
            "last_ready": st.get("last_ready"), "semantic_available": st.get("semantic_available")}


def append_watch_log(out: dict, path: pathlib.Path | None = None) -> pathlib.Path:
    p = path or (ROOT / "data/experiments/p2_watch_log.jsonl")
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(watch_summary(out), ensure_ascii=False) + "\n")
    return p


def ps_json(command: str):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    out = r.stdout.strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except Exception:
        return {"raw_preview": out[:500], "returncode": r.returncode}


def main():
    health = None
    try:
        r = subprocess.run([sys.executable, "tools/p2_health.py"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40)
        health = json.loads(r.stdout)
    except Exception as e:
        health = {"error": str(e)}
    ps = [p for p in (ps_json("Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^python(w)?\\.exe$' } | Select-Object ProcessId,ParentProcessId,WorkingSetSize,KernelModeTime,UserModeTime,CommandLine | ConvertTo-Json -Depth 3") or [])]
    if isinstance(ps, dict):
        ps = [ps]
    wanted = []
    for p in ps:
        cmd = str(p.get("CommandLine") or "")
        if "process_2_mind" in cmd or "process_4_voice" in cmd or "process_1_fast" in cmd or "keeper" in cmd:
            wanted.append({"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"),
                           "working_set_gb": round((p.get("WorkingSetSize") or 0) / 1024**3, 2),
                           "cmd": cmd[:160]})
    osmem = ps_json("Get-CimInstance Win32_OperatingSystem | Select-Object @{n='total_gb';e={[math]::Round($_.TotalVisibleMemorySize/1MB,2)}},@{n='free_gb';e={[math]::Round($_.FreePhysicalMemory/1MB,2)}} | ConvertTo-Json")
    state = ROOT / "data/state"
    mem = state / "dialogue_memory.json"
    m = {}
    if mem.exists():
        try:
            d = json.loads(mem.read_text(encoding="utf-8"))
            m = {"size_bytes": mem.stat().st_size, "turns": len(d.get("turns", [])),
                 "evicted": d.get("evicted"), "last_output_preview": str(d.get("last_output", ""))[:100],
                 "last_heard_preview": str(d.get("last_heard", ""))[:100],
                 "mtime": datetime.datetime.fromtimestamp(mem.stat().st_mtime).isoformat(timespec="seconds")}
        except Exception as e:
            m = {"error": str(e)}
    out = {"note": "Read-only observation; does not restart/kill/modify P2 or any file; snapshot only.",
           "time": datetime.datetime.now().isoformat(timespec="seconds"),
           "disk_free_gb": round(shutil.disk_usage(ROOT).free / 1024**3, 2),
           "os_memory": osmem,
           "relevant_processes": wanted,
           "p2_health": {k: health.get(k) for k in ("ok", "age_s", "max_age_s", "reason", "gate", "blocked",
                                                           "active", "source", "goal_total", "goal_idle_s", "errors",
                                                           "modules_ok")} if isinstance(health, dict) else health,
           "dialogue_memory": m,
           "dialogue_archive": {"size_gib": round((state / "dialogue_archive.jsonl").stat().st_size / 1024**3, 4),
                                "mtime": datetime.datetime.fromtimestamp((state / "dialogue_archive.jsonl").stat().st_mtime).isoformat(timespec="seconds")},
           "dialogue_archive_index": {"size_mib": round((state / "dialogue_archive_index.json").stat().st_size / 1024**2, 2),
                                      "mtime": datetime.datetime.fromtimestamp((state / "dialogue_archive_index.json").stat().st_mtime).isoformat(timespec="seconds")}}
    ds_path = state / "dialogue_status.json"
    if ds_path.exists():
        try:
            ds = json.loads(ds_path.read_text(encoding="utf-8"))
            lg = ds.get("last_goal") or {}
            out["dialogue_status"] = {
                "active_goal_text": ds.get("active_goal_text"),
                "active_goal_source": ds.get("active_goal_source"),
                "active_goal_attempts": ds.get("active_goal_attempts"),
                "goal_total": ds.get("goal_total"), "goal_idle_s": ds.get("goal_idle_s"),
                "goal_sources_window": ds.get("goal_sources_window"),
                "recalls": ds.get("recalls"), "archive_recalls": ds.get("archive_recalls"),
                "memory_reinforcements": ds.get("memory_reinforcements"),
                "evicted": ds.get("evicted"), "turns": ds.get("turns"),
                "last_goal": {k: lg.get(k) for k in ("text", "source", "reward", "success", "need_delta",
                                                      "prediction_error", "attempts", "action", "need_resolved", "created")},
                "last_candidate": ds.get("last_candidate"), "last_source": ds.get("last_source"),
                "last_ready": ds.get("last_ready"), "semantic_available": ds.get("semantic_available"),
                "last_recall": str(ds.get("last_recall", ""))[:200],
                "last_output": str(ds.get("last_output", ""))[:200],
            }
        except Exception as e:
            out["dialogue_status"] = {"error": str(e)}
    p2ws = [p.get("working_set_gb", 0.0) for p in wanted
            if "process_2_mind" in p.get("cmd", "") and p.get("working_set_gb", 0.0) > 0.1]
    max_ws = max(p2ws) if p2ws else None
    osfree = (osmem or {}).get("free_gb") if isinstance(osmem, dict) else None
    health_ok = bool(out["p2_health"].get("ok")) and bool(out["p2_health"].get("modules_ok"))
    out["alert"] = compute_alert(max_ws, osfree, health_ok)
    append_watch_log(out)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
