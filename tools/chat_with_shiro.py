"""Small visible chat window for shiro_alice's proto-dialogue (2026-12-09).

Input goes to data/input/inbox.txt (P4 already drains it). Replies are read
from data/output/utterances-YYYYMMDD.jsonl and printed here. This is a UI
adapter only; it does not generate language and never bypasses P4's speech gate.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
INBOX = ROOT / "data" / "input" / "inbox.txt"
OUT = ROOT / "data" / "output"


def _setup_console() -> None:
    try:
        k = ctypes.windll.kernel32
        k.SetConsoleOutputCP(65001)
        k.SetConsoleCP(65001)
        k.SetConsoleTitleW("小灯｜和她说话")
    except (AttributeError, OSError):
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _today_path() -> Path:
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    return OUT / f"utterances-{day}.jsonl"


def _read_new(path: Path, seen: int):
    if not path.exists():
        return seen, []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(line)
    new = []
    for line in rows[seen:]:
        try:
            new.append(json.loads(line).get("text", ""))
        except ValueError:
            pass
    return len(rows), new


def main() -> int:
    _setup_console()
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    INBOX.touch(exist_ok=True)
    print("小灯 proto-dialogue")
    print("输入一行，按 Enter；她说的话会自动出现。输入 退出 离开。")
    print("她可以不回；这是 gate 的选择，不是掉线。\n")
    path = _today_path()
    seen, recent = _read_new(path, 0)
    for text in recent[-3:]:
        print(f"小灯：{text}")
    while True:
        try:
            line = input("你：").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line in {"退出", "exit", "quit"}:
            return 0
        if not line:
            continue
        with INBOX.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
        path = _today_path()
        seen, new = _read_new(path, seen)
        for text in new:
            if text:
                print(f"小灯：{text}")
        time.sleep(0.05)


if __name__ == "__main__":
    raise SystemExit(main())
