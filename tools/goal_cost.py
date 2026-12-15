"""Audit today's DSH session token spend by goal round.

Usage:
    python tools/goal_cost.py              # latest session
    python tools/goal_cost.py <session.v4.jsonl.zstd>
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROUND_RE = re.compile(r"Round:\s*(\d+)/")


def iter_records(path: pathlib.Path):
    if path.suffix == ".zstd":
        zstd = shutil.which("zstd")
        if not zstd:
            raise RuntimeError("zstd not found")
        proc = subprocess.Popen(
            [zstd, "-dc", "--", str(path)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        assert proc.stdout is not None
        try:
            for raw in proc.stdout:
                raw = raw.strip()
                if raw:
                    try:
                        yield json.loads(raw)
                    except Exception:
                        continue
        finally:
            proc.stdout.close()
            proc.wait()
    else:
        with path.open("r", encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if raw:
                    try:
                        yield json.loads(raw)
                    except Exception:
                        continue


def summarize(records, limit: int = 10) -> dict:
    turn_usage: dict[int, int] = collections.Counter()
    turn_cache: dict[int, int] = collections.Counter()
    turn_round: dict[int, int] = {}
    current = 0
    total = 0
    total_cache = 0
    for obj in records:
        t = obj.get("type")
        d = obj.get("data") or {}
        if t == "turn/start":
            current = int(d.get("turn") or 0)
        elif t == "assistant/message":
            u = d.get("usage") or {}
            tok = int(u.get("totalTokens") or 0)
            cache = int(u.get("cacheReadTokens") or 0)
            turn = int(d.get("turn") or current)
            turn_usage[turn] += tok
            turn_cache[turn] += cache
            total += tok
            total_cache += cache
        elif t == "user/message":
            content = d.get("content")
            texts = []
            if isinstance(content, list):
                for x in content:
                    if isinstance(x, dict) and x.get("type") == "text":
                        texts.append(str(x.get("text", "")))
            elif isinstance(content, str):
                texts.append(content)
            m = ROUND_RE.search("\n".join(texts))
            if m:
                turn_round.setdefault(int(m.group(1)), current)
    round_usage: dict[int, int] = collections.Counter()
    round_cache: dict[int, int] = collections.Counter()
    for rnd, turn in turn_round.items():
        round_usage[rnd] = turn_usage.get(turn, 0)
        round_cache[rnd] = turn_cache.get(turn, 0)
    top = [
        {"round": rnd, "turn": turn_round[rnd], "tokens": tok,
         "cache_read": round_cache.get(rnd, 0)}
        for rnd, tok in sorted(
            round_usage.items(), key=lambda kv: -kv[1])[:limit]
    ]
    return {
        "goal_rounds": len(round_usage),
        "goal_tokens": sum(round_usage.values()),
        "goal_cache_read": sum(round_cache.values()),
        "total_tokens": total,
        "total_cache_read": total_cache,
        "top_rounds": top,
    }


def latest_session() -> pathlib.Path:
    root = pathlib.Path.home() / ".dsh" / "sessions"
    files = list(root.rglob("session.v4.jsonl.zstd"))
    if not files:
        raise FileNotFoundError(f"no session under {root}")
    return max(files, key=lambda p: p.stat().st_mtime)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("session", nargs="?")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    path = pathlib.Path(args.session) if args.session else latest_session()
    result = summarize(iter_records(path), args.limit)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"goal_rounds={result['goal_rounds']} "
              f"goal_tokens={result['goal_tokens']:,} "
              f"goal_cache_read={result['goal_cache_read']:,}")
        print(f"total_tokens={result['total_tokens']:,} "
              f"cache_read={result['total_cache_read']:,}")
        for row in result["top_rounds"]:
            print(f"round {row['round']:>3} turn {row['turn']:>4} "
                  f"tokens {row['tokens']:,} cache {row['cache_read']:,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
