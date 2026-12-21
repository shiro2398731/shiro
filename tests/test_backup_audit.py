"""Tests for read-only backup/disk integrity audit."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.stage_ii_backup_audit import ARCHIVE_BYTES, EXPECTED, audit_backups  # noqa: E402


def _clean():
    return [{"name": n, "manifest": True, "file_count": 10, "size_bytes": 129 * 1024 * 1024}
            for n in EXPECTED]


def test_clean_backup_set_passes_and_warns_only_near_low_disk():
    r = audit_backups(_clean(), 19.7, ARCHIVE_BYTES)
    assert r["ok"] is True and r["critical"] == [] and r["warnings"] == []
    assert r["snapshots"] == 5 and r["total_mib"] >= 600
    rw = audit_backups(_clean(), 7.0, ARCHIVE_BYTES)
    assert rw["ok"] is True and "disk_free_low_warning" in rw["warnings"]
    print("clean backup audit test passed")


def test_bad_backups_disk_and_archive_surface_as_critical():
    bad = _clean()[:-1]
    bad[0]["manifest"] = False
    bad[1]["file_count"] = 0
    r = audit_backups(bad, 3.0, ARCHIVE_BYTES + 1, expected_names=EXPECTED)
    assert r["ok"] is False
    for flag in ("missing_backup:p2_repair_20261221_1046", "missing_manifest:p2_repair_20261221_1029",
                 "empty_backup:p2_repair_20261221_1032", "backup_total_below_minimum",
                 "archive_size_changed", "disk_free_critical"):
        assert flag in r["critical"], flag
    print("bad backup audit detection test passed")


if __name__ == "__main__":
    test_clean_backup_set_passes_and_warns_only_near_low_disk()
    test_bad_backups_disk_and_archive_surface_as_critical()
