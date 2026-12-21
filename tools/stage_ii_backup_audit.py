"""Read-only backup/disk integrity audit for the 2026-12-21 P2 repair snapshots."""
from __future__ import annotations

import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/experiments/stage_ii_backup_audit.json"
EXPECTED = ["p2_repair_20261221_1029", "p2_repair_20261221_1032", "p2_repair_20261221_1040",
            "p2_repair_20261221_1043", "p2_repair_20261221_1046"]
ARCHIVE_BYTES = 5290979296


def audit_backups(backups: list[dict], disk_free_gb: float, archive_bytes: int,
                  expected_names=None, min_total_mib: float = 600.0,
                  min_free_gb: float = 5.0) -> dict:
    expected = list(EXPECTED if expected_names is None else expected_names)
    critical = []
    warnings = []
    names = {b.get("name") for b in backups}
    for name in expected:
        if name not in names:
            critical.append(f"missing_backup:{name}")
    total_bytes = 0
    for b in backups:
        name = b.get("name", "?")
        total_bytes += int(b.get("size_bytes", 0) or 0)
        if not b.get("manifest"):
            critical.append(f"missing_manifest:{name}")
        if int(b.get("file_count", 0) or 0) <= 0:
            critical.append(f"empty_backup:{name}")
    total_mib = total_bytes / (1024 * 1024)
    if total_mib < float(min_total_mib):
        critical.append("backup_total_below_minimum")
    if int(archive_bytes) != int(ARCHIVE_BYTES):
        critical.append("archive_size_changed")
    if float(disk_free_gb) < float(min_free_gb):
        critical.append("disk_free_critical")
    elif float(disk_free_gb) < 8.0:
        warnings.append("disk_free_low_warning")
    return {"ok": not critical, "critical": critical, "warnings": warnings,
            "snapshots": len(backups), "expected_snapshots": len(expected),
            "total_mib": round(total_mib, 2), "disk_free_gb": float(disk_free_gb),
            "archive_bytes": int(archive_bytes), "min_total_mib": float(min_total_mib),
            "min_free_gb": float(min_free_gb),
            "note": "Read-only integrity audit; does not modify/delete backups or live P2."}


def main():
    root = ROOT / "data/backups"
    infos = []
    for d in sorted(root.glob("p2_repair_20261221_*")):
        if not d.is_dir():
            continue
        files = [p for p in d.rglob("*") if p.is_file()]
        infos.append({"name": d.name, "manifest": (d / "manifest.json").exists(),
                      "file_count": len(files), "size_bytes": sum(p.stat().st_size for p in files),
                      "top_level": sorted(p.name for p in d.iterdir() if p.is_file())})
    usage = shutil.disk_usage(ROOT)
    archive = ROOT / "data/state/dialogue_archive.jsonl"
    out = {"time": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
           **audit_backups(infos, usage.free / (1024 ** 3), archive.stat().st_size),
           "backups": [{"name": b["name"], "manifest": b["manifest"], "file_count": b["file_count"],
                        "size_mib": round(b["size_bytes"] / (1024 * 1024), 2)} for b in infos]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
