"""Stage II S2-53: read-only disk/data inventory for safe maintenance planning (no deletions)."""
from __future__ import annotations

import datetime
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_disk_inventory.json"


def mb(n):
    return round(float(n) / (1024.0 * 1024.0), 2)


def main():
    data = ROOT / "data"
    files = []
    for p in data.rglob("*"):
        try:
            if not p.is_file() or p.is_symlink():
                continue
            st = p.stat()
            rel = str(p.relative_to(ROOT))
            files.append((st.st_size, rel, st.st_mtime))
        except OSError:
            continue
    files.sort(reverse=True)
    usage = shutil.disk_usage(ROOT)
    cat = {}
    for size, rel, _ in files:
        parts = pathlib.Path(rel).parts
        key = "/".join(parts[:3]) if len(parts) > 3 else "/".join(parts[:-1])
        cat[key] = cat.get(key, 0) + size
    out = {"note": "Read-only inventory; no deletion/rotation performed; numbers are a snapshot.",
           "disk": {"total_gb": round(usage.total / 1024**3, 2),
                    "used_gb": round(usage.used / 1024**3, 2),
                    "free_gb": round(usage.free / 1024**3, 2)},
           "data_total_gb": round(sum(s for s, _, _ in files) / 1024**3, 2),
           "file_count": len(files),
           "top_directories": [{"path": k, "gb": round(v / 1024**3, 2)}
                               for k, v in sorted(cat.items(), key=lambda kv: kv[1], reverse=True)[:15]],
           "largest_files": [{"path": rel, "mb": mb(size),
                              "modified": datetime.datetime.fromtimestamp(mtime).isoformat(timespec="seconds")}
                             for size, rel, mtime in files[:30]],
           "maintenance_candidates_need_authorization": []}
    for size, rel, _ in files:
        low = rel.lower()
        if low.startswith("data/logs/") or "utterances" in low or low.startswith("data/output/") or low.startswith("data/backups/"):
            out["maintenance_candidates_need_authorization"].append({"path": rel, "mb": mb(size)})
    out["maintenance_candidates_need_authorization"] = out["maintenance_candidates_need_authorization"][:30]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
