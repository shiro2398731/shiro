r"""她的观察窗（只读，2026-11-30）。

白默醒来看这个：
- 最近听到的话（外部记录）
- 她最近选中的思想符号（内部记录）
- P2 日志里的 heard/thought
- 各进程心跳年龄

不生成任何话、不改状态。

Run: .\.venv\Scripts\python.exe tools/observer.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEARD = ROOT / "data" / "experience" / "heard.jsonl"
THOUGHTS = ROOT / "data" / "experience" / "thoughts.jsonl"
P2LOG = ROOT / "data" / "logs" / "P2.log"
HEARTBEATS = {
    "P1": ROOT / "data" / "logs" / "P1.heartbeat",
    "P2": ROOT / "data" / "logs" / "P2.heartbeat",
    "P3": ROOT / "data" / "logs" / "P3.heartbeat",
    "P4": ROOT / "data" / "logs" / "P4.heartbeat",
}


def tail(path: Path, n: int) -> list[dict]:
    if not path.exists():
        return []
    out = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return out


def age(path: Path) -> str:
    if not path.exists():
        return "missing"
    return f"{max(0.0, time.time() - path.stat().st_mtime):.1f}s"


def main() -> int:
    print("== 她现在的观察窗 ==")
    print("进程心跳：" + "  ".join(f"{k}={age(v)}" for k, v in HEARTBEATS.items()))
    print("\n最近听到：")
    for r in tail(HEARD, 5):
        ctx = r.get("context", {})
        print(f"  {r.get('text','')}  (uid={ctx.get('uid')}, e={ctx.get('energy')})")
    print("\n最近思想（内部符号）：")
    ts = tail(THOUGHTS, 8)
    if not ts:
        print("  （还没有选中；不是假话，是她还没竞争出来）")
    for r in ts:
        extra = f"  ← {r['heard_text']}" if r.get("heard_text") else ""
        print(f"  {r.get('symbol')}  step={r.get('step')}{extra}")
    print("\nP2 最近日志：")
    try:
        for line in P2LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]:
            if "heard" in line or "thought" in line:
                print("  " + line)
    except OSError:
        pass
    print("\n计数：heard=%d  thoughts=%d" % (len(tail(HEARD, 10**9)),
                                             len(tail(THOUGHTS, 10**9))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
