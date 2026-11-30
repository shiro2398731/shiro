r"""和她交互：把你说的话投进她的 inbox。

只做投递，不生成回复、不接 LLM/prompt。
她听到后会写 data/experience/heard.jsonl；后续是否形成思想看 P2 日志/thoughts.jsonl。

用法：
  .\.venv\Scripts\python.exe tools\talk.py
  .\.venv\Scripts\python.exe tools\talk.py "在吗"
  .\.venv\Scripts\python.exe tools\talk.py --watch
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "data" / "input" / "inbox.txt"
HEARD = ROOT / "data" / "experience" / "heard.jsonl"
THOUGHTS = ROOT / "data" / "experience" / "thoughts.jsonl"


def send(text: str) -> None:
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    with INBOX.open("a", encoding="utf-8") as f:
        f.write(text.strip() + "\n")
    print(f"→ 已投递：{text.strip()}")


def tail_last(path: Path, n: int = 1, field: str = "text") -> list[str]:
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
        out = []
        for line in lines:
            try:
                out.append(str(json.loads(line).get(field, "")))
            except ValueError:
                continue
        return out
    except OSError:
        return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="*", help="一句话；不给就进入交互模式")
    ap.add_argument("--watch", action="store_true", help="投递后看一眼她听到/想起什么")
    a = ap.parse_args()

    if a.text:
        send(" ".join(a.text))
        if a.watch:
            time.sleep(1.0)
            h = tail_last(HEARD, 1)
            if h:
                print("  听到记录：", h[-1])
            t = tail_last(THOUGHTS, 1, field="symbol")
            if t:
                print("  思想记录：", t[-1])
        return 0

    print("和她说话（只投递；她不会自动回话）")
    print("输入 :q 退出")
    while True:
        try:
            line = input("妈妈> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line in (":q", "quit", "exit"):
            break
        if line:
            send(line)
            if a.watch:
                time.sleep(0.8)
                t = tail_last(THOUGHTS, 1, field="symbol")
                if t:
                    print("  思想记录：", t[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
