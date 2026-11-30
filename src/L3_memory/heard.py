r"""L3 听到的记忆（2026-11-30）。

两件事分开：
- 外部记录：原文 + 当时状态，给观察者看（data/experience/heard.jsonl）；
- 内部表示：稳定的哈希向量（不是 LLM），给后续 ΔT 当经历输入用。

这里只做存储/读取/向量化；不生成回复、不接 prompt。
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

PATH = Path("data/experience/heard.jsonl")


@dataclass
class HeardRecord:
    t: float
    text: str
    source: str
    context: dict
    vector: list[float]

    def to_dict(self) -> dict:
        return {
            "t": self.t,
            "text": self.text,
            "source": self.source,
            "context": self.context,
            "vector": self.vector,
        }


def vectorize(text: str, dim: int = 16) -> list[float]:
    """稳定哈希向量；只是经历输入，不代表语义理解。"""
    raw = hashlib.sha256(text.encode("utf-8")).digest()
    vals = []
    for i in range(dim):
        b = raw[i % len(raw)]
        vals.append((b / 255.0) * 2.0 - 1.0)
    return vals


class HeardMemory:
    def __init__(self, path: str | Path = PATH):
        self.path = Path(path)

    def append(self, text: str, source: str = "P4",
               context: Optional[dict] = None) -> HeardRecord:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rec = HeardRecord(
            t=time.time(),
            text=str(text),
            source=str(source),
            context=dict(context or {}),
            vector=vectorize(str(text)),
        )
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec.to_dict(), ensure_ascii=False) + "\n")
        return rec

    def read_since(self, offset: int = 0) -> tuple[list[HeardRecord], int]:
        if not self.path.exists():
            return [], offset
        rows = []
        with self.path.open("r", encoding="utf-8", errors="replace") as f:
            f.seek(int(offset))
            while True:
                line = f.readline()
                if not line:
                    break
                try:
                    d = json.loads(line)
                    rows.append(HeardRecord(
                        t=float(d.get("t", 0.0)),
                        text=str(d.get("text", "")),
                        source=str(d.get("source", "")),
                        context=dict(d.get("context", {})),
                        vector=[float(x) for x in d.get("vector", [])],
                    ))
                except (ValueError, TypeError):
                    continue
            new_offset = f.tell()
        return rows, new_offset
