"""Audit every tools/*coverage.py rule-coverage script in a subprocess."""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def main():
    scripts = sorted(x for x in ROOT.glob("tools/*coverage.py") if x.name != "audit_coverage.py")
    bad = []
    for p in scripts:
        try:
            r = subprocess.run([str(PY), str(p)], cwd=ROOT, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=60)
            line = (r.stdout.strip().splitlines() or [""])[-1]
            ok = r.returncode == 0 and "100/100" in line
            print(("OK " if ok else "BAD "), p.name, "|", line[:140], flush=True)
            if not ok:
                bad.append((p.name, r.returncode, line[:140], r.stderr[-200:]))
        except subprocess.TimeoutExpired:
            print("TIMEOUT", p.name, flush=True)
            bad.append((p.name, "timeout", "", ""))
    print(f"\ncoverage scripts: {len(scripts)} bad: {len(bad)}")
    for b in bad:
        print("BAD", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
