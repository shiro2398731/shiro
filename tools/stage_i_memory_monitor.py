"""Stage I: read-only memory health monitor (temp l5 copy, reads folder notebook)."""
from __future__ import annotations

import collections
import json
import pathlib
import pickle
import shutil
import sys
import tempfile
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
L5 = ROOT / "data/state/l5.pkl"
NOTEBOOK = ROOT / "data/memory/folded.jsonl"
OUTDIR = ROOT / "data/experiments"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(L5, tmp)
    payload = pickle.loads(tmp.read_bytes())
    attrs = payload["attractors"]
    n = len(attrs)
    peaks = np.asarray([float(a.get("_peak_surprise", 0.0) or 0.0) for a in attrs])
    counts = np.asarray([len(a.get("members") or []) for a in attrs])
    def layer(frac):
        k = max(1, int(n * frac))
        idx = np.argsort(-peaks, kind="stable")[:k]
        return {"n": k, "with_members": int((counts[idx] > 0).sum()),
                "with_2plus": int((counts[idx] >= 2).sum()),
                "members_total": int(counts[idx].sum())}
    live = {
        "regions": n, "total_steps": int(payload.get("total_steps", 0)),
        "total_members": int(counts.sum()), "regions_with_members": int((counts > 0).sum()),
        "top5_peak": layer(0.05), "top10_peak": layer(0.10), "top25_peak": layer(0.25),
        "peak_median_with_members": float(np.median(peaks[counts > 0])) if (counts > 0).any() else None,
        "peak_median_without_members": float(np.median(peaks[counts == 0])) if (counts == 0).any() else None,
    }
    book = {"path": str(NOTEBOOK.relative_to(ROOT)), "exists": NOTEBOOK.exists()}
    if NOTEBOOK.exists():
        rows = 0; uids = collections.Counter(); missing_peak = 0; members_none = 0; members_nonempty = 0
        with NOTEBOOK.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rows += 1
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                u = r.get("uid")
                if u is not None:
                    uids[u] += 1
                if r.get("_peak_surprise") is None:
                    missing_peak += 1
                mem = r.get("members")
                if mem is None:
                    members_none += 1
                elif mem:
                    members_nonempty += 1
        book.update({"bytes": NOTEBOOK.stat().st_size, "rows": rows,
                     "unique_uids": len(uids), "duplicate_uids": int(sum(v - 1 for v in uids.values() if v > 1)),
                     "rows_missing_peak": missing_peak, "rows_members_none": members_none,
                     "rows_members_nonempty": members_nonempty})
    out = {"sampled_at_local": time.strftime("%Y-%m-%d %H:%M:%S"), "live": live, "notebook": book}
    OUTDIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = OUTDIR / f"stage_i_memory_monitor_{stamp}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTDIR / "stage_i_memory_monitor_latest.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("saved", path)


if __name__ == "__main__":
    main()
