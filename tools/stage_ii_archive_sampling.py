"""Stage II S2-55: read-only archive sampling (head/tail complete lines; no full read, no deletion/rebuild)."""
from __future__ import annotations

import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.framework.dialogue import is_repetitive_text  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_archive_sampling.json"


def read_sample(archive: pathlib.Path, part: str, max_bytes: int = 2 * 1024 * 1024):
    size = archive.stat().st_size
    with archive.open("rb") as f:
        if part == "head":
            raw = f.read(max_bytes)
            lines = raw.split(b"\n")[:-1]
        else:
            f.seek(max(0, size - max_bytes))
            raw = f.read()
            lines = raw.split(b"\n")[1:]
    rows = []
    bad = 0
    line_lengths = []
    for line in lines:
        line_lengths.append(len(line))
        try:
            row = json.loads(line.decode("utf-8", errors="replace"))
            if isinstance(row, dict):
                rows.append(row)
        except Exception:
            bad += 1
    texts = [str(r.get("text", "")) for r in rows]
    rep = sum(1 for t in texts if is_repetitive_text(t))
    ts = sorted(str(r.get("t")) for r in rows if r.get("t"))
    return {"part": part, "bytes_read": len(raw), "complete_lines": len(lines),
            "parsed_rows": len(rows), "unparsed_lines": bad,
            "repetitive_rows": rep, "repetitive_fraction": rep / max(1, len(rows)),
            "roles": dict(collections.Counter(str(r.get("role")) for r in rows)),
            "provenance": dict(collections.Counter(str(r.get("provenance")) for r in rows)),
            "timestamp_min": ts[0] if ts else None, "timestamp_max": ts[-1] if ts else None,
            "line_len_min": min(line_lengths) if line_lengths else None,
            "line_len_max": max(line_lengths) if line_lengths else None,
            "line_len_mean": (sum(line_lengths) / len(line_lengths)) if line_lengths else None,
            "text_len_max": max((len(t) for t in texts), default=0),
            "top_texts": [{"text_preview": t[:90], "count_in_sample": c}
                          for t, c in collections.Counter(texts).most_common(5)]}


def main():
    archive = ROOT / "data/state/dialogue_archive.jsonl"
    s1 = archive.stat().st_size
    time.sleep(2.0)
    s2 = archive.stat().st_size
    out = {"note": "Read-only head/tail sampling; no full 5GB read; no deletion/rebuild/rotation; no live P2 mutation.",
           "archive_bytes_before": s1, "archive_bytes_after_2s": s2, "delta_2s": s2 - s1,
           "samples": [read_sample(archive, "head"), read_sample(archive, "tail")]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
