"""Stage II S2-56: read-only probe of candidate short-fragment loop detector on archive head/tail samples."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.short_loop_research import (  # noqa: E402
    is_short_fragment_loop, short_fragment_loop_score,
)
from src.L5_cognition.framework.dialogue import is_repetitive_text  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_short_loop_probe.json"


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
            if isinstance(r, dict): rows.append(r)
        except Exception:
            pass
    return rows


def main():
    out = {"note": "Read-only archive head/tail samples; candidate-only detector, NOT wired into live P2; no LLM.",
           "samples": []}
    for part in ("head", "tail"):
        rows = sample_rows(part)
        old = 0; new = 0; either = 0; old_only = 0; new_only = 0
        caught_examples = []
        for r in rows:
            t = str(r.get("text", ""))
            o = is_repetitive_text(t); n = is_short_fragment_loop(t)
            old += int(o); new += int(n); either += int(o or n)
            if o and not n: old_only += 1
            if n and not o:
                new_only += 1
                if len(caught_examples) < 10:
                    caught_examples.append({"text_preview": t[:120], "score": short_fragment_loop_score(t)["score"],
                                             "reasons": short_fragment_loop_score(t)["reasons"]})
        out["samples"].append({"part": part, "rows": len(rows),
                               "old_guard_true": old, "new_candidate_true": new,
                               "either_true": either, "old_only": old_only, "new_only": new_only,
                               "old_rate": old / max(1, len(rows)), "new_rate": new / max(1, len(rows)),
                               "new_only_examples": caught_examples})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
