"""Stage II S2-54: read-only forensics for dialogue archive / current dialogue memory (no deletion, no rebuild)."""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_archive_forensics.json"


def main():
    state = ROOT / "data/state"
    archive = state / "dialogue_archive.jsonl"
    index = state / "dialogue_archive_index.json"
    live_mem = state / "dialogue_memory.json"
    s1 = archive.stat().st_size if archive.exists() else None
    time.sleep(3.0)
    s2 = archive.stat().st_size if archive.exists() else None
    tail_rows = []
    if archive.exists() and s1:
        with archive.open("rb") as f:
            f.seek(max(0, s1 - 64 * 1024))
            raw = f.read().decode("utf-8", errors="replace")
        for line in raw.splitlines()[-4:]:
            try:
                row = json.loads(line)
                tail_rows.append({"role": row.get("role"), "text_preview": str(row.get("text", ""))[:120],
                                  "t": row.get("t"), "provenance": row.get("provenance")})
            except Exception:
                pass
    mem_stats = {"exists": live_mem.exists()}
    if live_mem.exists():
        try:
            d = json.loads(live_mem.read_text(encoding="utf-8"))
            turns = d.get("turns", [])
            mem_stats.update({"size_bytes": live_mem.stat().st_size,
                              "turns": len(turns), "capacity": d.get("capacity"),
                              "evicted": d.get("evicted"), "last_output": str(d.get("last_output", ""))[:160],
                              "last_heard": str(d.get("last_heard", ""))[:160]})
        except Exception as e:
            mem_stats["parse_error"] = str(e)
    out = {"note": "Read-only forensics; no deletion/rebuild/rotation; no live P2 mutation; no LLM.",
           "archive": {"exists": archive.exists(), "size_bytes_before": s1, "size_bytes_after_3s": s2,
                        "delta_3s": (s2 - s1) if (s1 is not None and s2 is not None) else None,
                        "tail_sampled_rows": tail_rows},
           "archive_index": {"exists": index.exists(), "size_bytes": index.stat().st_size if index.exists() else None},
           "live_dialogue_memory": mem_stats,
           "code_paths": ["src/L5_cognition/framework/dialogue.py:_append (evicts lowest salience -> append archive)",
                          "src/L5_cognition/framework/dialogue.py:rebuild_archive_index (reads whole archive, writes index)",
                          "src/runtime/process_2_mind.py:441-442/574-575 (live P2 paths)"]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
