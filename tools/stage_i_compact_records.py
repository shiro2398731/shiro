"""Stage I: compact representative-member record storage bill (read-only temp l5)."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.memory_research import compact_region_record  # noqa: E402


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    d = pickle.loads(tmp.read_bytes())
    attrs = d["attractors"]
    with_members = []
    for a in attrs:
        mem = a.get("members")
        if mem:
            with_members.append(a)
    rows = []
    for r in (0, 2, 4):
        records = [compact_region_record(a, max_members=r) for a in with_members]
        encoded = [json.dumps(rec, ensure_ascii=False).encode("utf-8") for rec in records]
        total = sum(len(x) for x in encoded)
        rows.append({
            "max_members": r, "regions": len(records), "total_json_bytes": total,
            "bytes_per_record_mean": total / max(1, len(records)),
            "bytes_total_MB": total / (1024 * 1024),
            "peak_present": sum("_peak_surprise" in rec and rec["_peak_surprise"] is not None for rec in records),
            "members_nonempty": sum(bool(rec["members"]) for rec in records),
            "member_count_mean": sum(rec["member_count"] for rec in records) / max(1, len(records)),
            "raw_member_bytes_float32": sum(rec["member_count"] * 128 * 4 for rec in records),
        })
    out = {"live_regions": len(attrs), "regions_with_members": len(with_members), "rows": rows}
    path = ROOT / "data/experiments/stage_i_compact_records_results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", path)


if __name__ == "__main__":
    main()
