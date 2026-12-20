"""Stage II S2-62: short read-only P2 trend sampling (reuses resource_observe; no live changes)."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_p2_trend.json"


def main(samples: int = 4, interval_s: float = 4.0):
    rows = []
    for i in range(samples):
        if i:
            time.sleep(interval_s)
        r = subprocess.run([sys.executable, "tools/stage_ii_resource_observe.py"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        try:
            d = json.loads(r.stdout)
            p2 = [p for p in d.get("relevant_processes", [])
                  if "process_2_mind" in p.get("cmd", "") and p.get("working_set_gb", 0) > 0.1]
            rows.append({"time": d.get("time"),
                         "p2_ws_gb": p2[0]["working_set_gb"] if p2 else None,
                         "os_free_gb": (d.get("os_memory") or {}).get("free_gb"),
                         "disk_free_gb": d.get("disk_free_gb"),
                         "health_ok": (d.get("p2_health") or {}).get("ok"),
                         "age_s": (d.get("p2_health") or {}).get("age_s"),
                         "errors": (d.get("p2_health") or {}).get("errors"),
                         "modules_ok": (d.get("p2_health") or {}).get("modules_ok"),
                         "active": (d.get("p2_health") or {}).get("active"),
                         "source": (d.get("p2_health") or {}).get("source"),
                         "goal_idle_s": (d.get("p2_health") or {}).get("goal_idle_s"),
                         "evicted": (d.get("dialogue_memory") or {}).get("evicted"),
                         "last_output": (d.get("dialogue_memory") or {}).get("last_output_preview"),
                         "mem_mtime": (d.get("dialogue_memory") or {}).get("mtime"),
                         "archive_mtime": (d.get("dialogue_archive") or {}).get("mtime"),
                         "index_mib": (d.get("dialogue_archive_index") or {}).get("size_mib"),
                         "index_mtime": (d.get("dialogue_archive_index") or {}).get("mtime")})
        except Exception as e:
            rows.append({"error": str(e), "returncode": r.returncode})
    out = {"note": "Read-only trend samples via resource_observe; no P2/file modifications; short window only.",
           "samples": rows}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
