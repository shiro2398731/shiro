"""Stage II S2-57: read-only cross-turn repetition candidate probe on archive head/tail."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.short_loop_research import (  # noqa: E402
    combined_repeat_score, cross_turn_repeat_score,
)

OUT = ROOT / "data/experiments/stage_ii_cross_turn_probe.json"


def sample_rows(part: str, max_bytes: int = 2 * 1024 * 1024):
    p = ROOT / "data/state/dialogue_archive.jsonl"
    size = p.stat().st_size
    with p.open("rb") as f:
        if part == "head":
            raw = f.read(max_bytes); lines = raw.split(b"\n")[:-1]
        else:
            f.seek(max(0, size - max_bytes)); raw = f.read(); lines = raw.split(b"\n")[1:]
    rows = []
    for ln in lines:
        try:
            r = json.loads(ln.decode("utf-8", errors="replace"))
            if isinstance(r, dict):
                rows.append(r)
        except Exception:
            pass
    return rows


def main():
    out = {"note": "Read-only archive head/tail samples; cross-turn detector candidate only; NOT wired live; no LLM.",
           "rows": []}
    for part in ("head", "tail"):
        rows = sample_rows(part)
        hist = []
        cross = 0; internal = 0; either = 0
        examples = []
        for r in rows:
            t = str(r.get("text", ""))
            cs = cross_turn_repeat_score(t, hist)
            co = combined_repeat_score(t, hist)
            cross += int(cs["flagged"]); internal += int(co["internal_flagged"]); either += int(co["flagged"])
            if cs["flagged"] and len(examples) < 10:
                examples.append({"text_preview": t[:120], "count_with_candidate": cs["count_with_candidate"],
                                 "window_used": cs["window_used"], "ratio": cs["ratio"]})
            hist.append(t)
            if len(hist) > 10:
                del hist[:-10]
        out["rows"].append({"part": part, "rows": len(rows),
                            "internal_flagged": internal,
                            "cross_turn_flagged": cross,
                            "combined_flagged": either,
                            "cross_turn_rate": cross / max(1, len(rows)),
                            "combined_rate": either / max(1, len(rows)),
                            "cross_turn_examples": examples})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
