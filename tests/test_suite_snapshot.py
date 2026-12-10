"""Timeout snapshot contract test (2026-12-10)."""
from __future__ import annotations

import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from tools.suite_snapshot import capture_timeout_snapshot  # noqa: E402


def test_snapshot_contains_process_diagnostics():
    path = capture_timeout_snapshot(
        "test_suite_snapshot", 0.01, "unit_probe")
    assert path.exists()
    row = json.loads(path.read_text(encoding="utf-8"))
    assert row["test"] == "test_suite_snapshot"
    assert row["reason"] == "unit_probe"
    assert "python_processes" in row
    assert "cpu_load" in row
    assert "cpu_count" in row
    print("       snapshot:", path.name)


if __name__ == "__main__":
    test_snapshot_contains_process_diagnostics()
    print("\n1/1 passed")
