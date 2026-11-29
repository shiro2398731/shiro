r"""和她说话：把一行文字投进 data/input/inbox.txt，等她的 L6 输出。

用法：
    .\.venv\Scripts\python.exe tools/talk.py "你今天怎么样"
    .\.venv\Scripts\python.exe tools/talk.py --wait 60 "在吗"

只做两件事：写 inbox（P4 会读并发布 l6.text.signal）、tail data/output/utterances-*.jsonl。
不直接改她的状态。
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "data" / "input" / "inbox.txt"
OUT = ROOT / "data" / "output"


def latest_utterances(limit: int = 3) -> list[dict]:
    files = sorted(OUT.glob("utterances-*.jsonl"))
    if not files:
        return []
    rows = []
    try:
        for line in files[-1].read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
            rows.append(json.loads(line))
    except (OSError, ValueError):
        pass
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="+")
    ap.add_argument("--wait", type=float, default=0.0,
                    help="投递后等多少秒，打印新出现的输出")
    a = ap.parse_args()
    text = " ".join(a.text).strip()
    if not text:
        print("empty")
        return 2
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    with INBOX.open("a", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"→ 投进 inbox：{text}")

    if a.wait > 0:
        before = latest_utterances(1)
        before_t = before[-1].get("t") if before else None
        deadline = time.time() + a.wait
        print(f"… 等她的输出（最多 {a.wait:.0f}s）")
        while time.time() < deadline:
            time.sleep(1.0)
            rows = latest_utterances(5)
            new = [r for r in rows if r.get("t") and r.get("t") != before_t]
            if new:
                for r in new:
                    print(f"她说：{r.get('text') or '（静音）'}")
                return 0
        print("（没有新输出：可能闸没开/翻译器缺席）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
