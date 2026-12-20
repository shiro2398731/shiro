"""Stage II S2-84: read-only summary/trend report over structured P2 watch log."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_watch_report.json"


def summarize_watch(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0}
    ws = [(r.get("p2_ws_gb"), r.get("time")) for r in rows if r.get("p2_ws_gb") is not None]
    osf = [(r.get("os_free_gb"), r.get("time")) for r in rows if r.get("os_free_gb") is not None]
    alerts = {}
    for r in rows:
        a = str(r.get("alert", "unknown")); alerts[a] = alerts.get(a, 0) + 1
    active_seq = []
    for r in rows:
        a = r.get("active_goal_text")
        if not active_seq or active_seq[-1] != a:
            active_seq.append(a)
    ev = [(r.get("evicted"), r.get("time")) for r in rows if r.get("evicted") is not None]
    health_ok = sum(1 for r in rows if r.get("health_ok") is True and r.get("modules_ok") is True)
    return {"n": len(rows), "first_time": rows[0].get("time"), "last_time": rows[-1].get("time"),
            "alerts": alerts, "health_ok_fraction": health_ok / len(rows),
            "ws_min": min(ws)[0] if ws else None, "ws_min_time": min(ws)[1] if ws else None,
            "ws_max": max(ws)[0] if ws else None, "ws_max_time": max(ws)[1] if ws else None,
            "os_free_min": min(osf)[0] if osf else None, "os_free_min_time": min(osf)[1] if osf else None,
            "evicted_first": ev[0][0] if ev else None, "evicted_last": ev[-1][0] if ev else None,
            "evicted_delta": (ev[-1][0] - ev[0][0]) if len(ev) >= 2 else None,
            "active_goal_text_transitions": active_seq,
            "recalls_last": rows[-1].get("recalls"), "archive_recalls_last": rows[-1].get("archive_recalls")}


def main():
    log = ROOT / "data/experiments/p2_watch_log.jsonl"
    rows = []
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    out = {"note": "Read-only trend summary of watch log; no live changes/LLM.", "source": str(log.relative_to(ROOT)),
           **summarize_watch(rows)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
