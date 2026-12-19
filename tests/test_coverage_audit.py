"""Run the coverage-script audit as part of the test suite."""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def test_coverage_scripts_all_green():
    r = subprocess.run([str(PY), str(ROOT / "tools/audit_coverage.py")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    tail = "\n".join(r.stdout.strip().splitlines()[-4:])
    print(tail)
    assert r.returncode == 0, tail + "\n" + r.stderr[-500:]


if __name__ == "__main__":
    test_coverage_scripts_all_green()
    print("\n1/1 passed")
