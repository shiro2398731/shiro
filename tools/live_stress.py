"""Rapid live input stress: check output_errors and framework expressions."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "data" / "input" / "inbox.txt"
STATUS = ROOT / "data" / "state" / "dialogue_status.json"
LOGS = ROOT / "data" / "logs"
import sys
sys.path.insert(0, str(ROOT))
from src.L5_cognition.framework.dialogue import PROBE_MARKER  # noqa: E402


def main() -> int:
    latest = sorted(LOGS.glob("P2*.log"), key=lambda p: p.stat().st_mtime)
    if not latest:
        print("no P2 log")
        return 2
    log = latest[-1]
    before = log.read_text(encoding="utf-8", errors="replace")
    offset = len(before)
    texts = [f"压力{i}" for i in range(1, 13)]
    with INBOX.open("a", encoding="utf-8") as fh:
        for text in texts:
            fh.write(PROBE_MARKER + text + "\n")
            fh.flush()
            time.sleep(0.4)
    time.sleep(8)
    after = log.read_text(encoding="utf-8", errors="replace")[offset:]
    status = {}
    try:
        status = json.loads(STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    row = {
        "inputs": len(texts),
        "expressions": after.count("[P2] framework expression:"),
        "candidates": after.count("[P2] candidate:"),
        "output_dropped": after.count("output event dropped"),
        "output_submit_failed": after.count("output submit failed"),
        "output_errors": status.get("output_errors"),
        "pending": status.get("gate_pending"),
        "build": status.get("build"),
        "log": str(log),
    }
    print(json.dumps(row, ensure_ascii=False, indent=2))
    ok = (row["output_errors"] == 0 and row["output_dropped"] == 0
          and row["output_submit_failed"] == 0)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
