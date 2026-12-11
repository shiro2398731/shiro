"""Live probe for the three dialogue loops.

Checks:
1. candidate != incoming text (no raw echo);
2. second rapid input is gated (ready=False);
3. a framework expression actually appears.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L6_expression.learned import tokens  # noqa: E402
from src.L5_cognition.framework.dialogue import PROBE_MARKER  # noqa: E402

INBOX = ROOT / "data" / "input" / "inbox.txt"
LOGS = ROOT / "data" / "logs"


def _latest_p2_log() -> Path:
    rows = sorted(LOGS.glob("P2*.log"), key=lambda p: p.stat().st_mtime)
    if not rows:
        raise FileNotFoundError("no P2 log")
    return rows[-1]


def _tail_after(path: Path, offset: int) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[offset:]
    except OSError:
        return ""


def _wait_for(path: Path, offset: int, needle: str, timeout: float):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = _tail_after(path, offset)
        if needle in text:
            return text
        time.sleep(0.2)
    return _tail_after(path, offset)


def main() -> int:
    log = _latest_p2_log()
    start = len(log.read_text(encoding="utf-8", errors="replace"))
    inputs = ["回合甲", "回合乙", "晚安"]
    rows = []
    for index, text in enumerate(inputs):
        with INBOX.open("a", encoding="utf-8") as fh:
            fh.write(PROBE_MARKER + text + "\n")
        heard = _wait_for(log, start, f"[P2] cognitive heard: {text!r}", 8.0)
        cand_lines = [ln for ln in heard.splitlines()
                      if "[P2] candidate:" in ln]
        candidate_line = cand_lines[-1] if cand_lines else ""
        row = {
            "input": text,
            "candidate_line": candidate_line,
            "no_raw_echo": bool(candidate_line) and text not in candidate_line,
            "gated": "ready=False" in candidate_line,
            "candidate_len": len(tokens(candidate_line.split("'")[1]))
            if "candidate:" in candidate_line and "'" in candidate_line
            else 0,
            "overlap": len(set(tokens(text)) &
                           set(tokens(candidate_line.split("'")[1])))
            if "candidate:" in candidate_line and "'" in candidate_line
            else 0,
        }
        rows.append(row)
        if index == 0:
            # Keep the next input inside the 2s gate window.
            continue
        time.sleep(2.2)

    expr = _wait_for(log, start, "[P2] framework expression:", 8.0)
    expression_ok = "[P2] framework expression:" in expr
    first_ok = rows[0]["no_raw_echo"]
    gate_ok = rows[1]["gated"]
    row = {
        "rows": rows,
        "first_no_raw_echo": first_ok,
        "second_gated": gate_ok,
        "framework_expression": expression_ok,
        "ts": datetime.now(timezone.utc).isoformat(),
        "log": str(log),
    }
    out = ROOT / "data" / "exp" / (
        "dialogue_loop_probe_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + ".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(row, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(json.dumps(row, ensure_ascii=False))
    print(f"report={out}")
    return 0 if first_ok and gate_ok and expression_ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
