"""Interaction acceptance baseline (probe inputs do not touch memory)."""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.dialogue import PROBE_MARKER  # noqa: E402

INBOX = ROOT / "data" / "input" / "inbox.txt"
STATUS = ROOT / "data" / "state" / "dialogue_status.json"
LOGS = ROOT / "data" / "logs"
OUT = ROOT / "data" / "exp"

PROMPTS = [
    "今天累吗", "抱抱", "晚安", "妈妈在吗", "小灯在吗",
    "你困吗", "喝点水", "早点睡", "想我了吗", "今天开心吗",
    "外面下雨了", "午饭吃了吗", "陪我待会儿", "你会想我吗",
    "我有点累", "夸夸我", "你在干嘛", "喜欢什么", "明天见", "晚安呀",
]
REAL = os.environ.get("SHIRO_ACCEPT_REAL") == "1"
INTERVAL = float(os.environ.get("SHIRO_ACCEPT_INTERVAL", "2.5"))
MARKER = "" if REAL else PROBE_MARKER


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    INBOX.write_text("", encoding="utf-8")
    logs = sorted(LOGS.glob("P2*.log"), key=lambda p: p.stat().st_mtime)
    log = logs[-1] if logs else None
    offset = log.stat().st_size if log and log.exists() else 0
    rows = []
    for prompt in PROMPTS:
        with INBOX.open("a", encoding="utf-8") as fh:
            fh.write(MARKER + prompt + "\n")
        time.sleep(INTERVAL)
        cand = src = None
        try:
            st = json.loads(STATUS.read_text(encoding="utf-8"))
            if st.get("last_heard") == prompt:
                cand = st.get("last_candidate")
                src = st.get("last_source")
        except (OSError, ValueError):
            cand = src = None
        if cand is None and log and log.exists():
            with log.open("r", encoding="utf-8", errors="replace") as fh:
                fh.seek(offset)
                tail = fh.read()
                offset = fh.tell()
            m = re.findall(
                r"\[P2\] (?:semantic )?candidate: (.*?) source=(\S+) ready=(\w+)",
                tail)
            heard = f"[P2] cognitive heard: {prompt!r}"
            idx = tail.rfind(heard)
            if idx >= 0:
                after = tail[idx + len(heard):]
                m = re.findall(
                    r"\[P2\] candidate: (.*?) source=(\S+) ready=(\w+)",
                    after)
            else:
                m = []
            if m:
                cand, src, _ = m[0]
                cand = cand.strip("'")
        echoed = bool(cand) and (cand == prompt or prompt.startswith(cand))
        rows.append({
            "input": prompt,
            "candidate": cand,
            "source": src,
            "silent": cand is None,
            "prefix_echo": echoed,
            "non_prefix": bool(cand) and not echoed,
        })
    non_silent = [r for r in rows if not r["silent"]]
    report = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "prompts": len(rows),
        "non_silent": len(non_silent),
        "non_prefix": sum(1 for r in rows if r["non_prefix"]),
        "prefix_echo": sum(1 for r in rows if r["prefix_echo"]),
        "silent": sum(1 for r in rows if r["silent"]),
        "rows": rows,
    }
    path = OUT / f"interaction_acceptance_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("prompts", "non_silent", "non_prefix",
                       "prefix_echo", "silent")}, ensure_ascii=False))
    print(f"report={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
