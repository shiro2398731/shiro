"""Live probe: append input to inbox and measure P2 framework expression."""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "data" / "input" / "inbox.txt"
P2_LOG = ROOT / "data" / "logs" / "P2.live.log"


def _found(log_text: str, text: str) -> bool:
    return f"[P2] framework expression: {text!r}" in log_text


def main() -> int:
    samples = ["探针一", "探针二", "探针三", "探针四", "探针五"]
    if not P2_LOG.exists():
        print(f"missing P2 log: {P2_LOG}")
        return 2
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    start_len = len(P2_LOG.read_text(encoding="utf-8",
                                     errors="replace"))
    rows = []
    for text in samples:
        sent = time.monotonic()
        with INBOX.open("a", encoding="utf-8") as fh:
            fh.write(text + "\n")
        matched = None
        deadline = sent + 8.0
        while time.monotonic() < deadline:
            try:
                text_now = P2_LOG.read_text(encoding="utf-8",
                                           errors="replace")[start_len:]
            except OSError:
                text_now = ""
            if _found(text_now, text):
                matched = time.monotonic()
                break
            time.sleep(0.2)
        rows.append({
            "input": text,
            "output": text if matched else None,
            "latency_ms": round((matched - sent) * 1000, 2)
            if matched else None,
            "ok": matched is not None,
        })
        print(rows[-1], flush=True)
        start_len = len(P2_LOG.read_text(encoding="utf-8",
                                         errors="replace"))

    out_dir = ROOT / "data" / "exp"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / (
        "framework_live_probe_"
        + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    path.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    ok = sum(1 for r in rows if r["ok"])
    print(f"probe ok={ok}/{len(rows)} report={path}")
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
