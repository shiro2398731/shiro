r"""E1：她的经验账本（2026-12-02）。

只记录，不参与决策：
  pre(step, uid, energy, tension_sum/max, attention, action)
  action(hold/leave)
  post(同字段 + transition)
  heard(这一步听到的话，若有)

文件：data/experience/ledger.jsonl

之后用这些行训练/评估“动作会带来什么后果”，先不接 L6。
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

PATH = Path("data/experience/ledger.jsonl")


def snapshot(stream) -> dict:
    """读当前状态；只用 O(1)/O(tensions) 字段，不调 stream_state() 的全区域扫描。"""
    uid = getattr(getattr(stream, "detector", None), "current_attractor", None)
    last = getattr(getattr(stream, "drive", None), "last", None) or []
    amounts = [float(t.amount) for t in last]
    return {
        "step": int(getattr(stream, "_step_count", 0)),
        "uid": None if uid is None else int(uid),
        "energy": round(float(getattr(stream, "energy", 0.0)), 5),
        "tension_sum": round(sum(amounts), 5),
        "tension_max": round(max(amounts), 5) if amounts else 0.0,
        "attention": round(float(getattr(
            getattr(stream, "attention", None), "recent_bits", 0.0)), 5),
        "growth": round(float(getattr(getattr(stream, "growth", None),
                                      "pressure", 0.0)), 5),
        "growth_enabled": bool(getattr(stream, "use_growth_drive", False)),
        "growth_threshold": round(float(getattr(stream, "growth_threshold", 0.0)), 5),
        "new_region": bool(getattr(stream, "_last_new_region", False)),
        "leave_target": (None if getattr(stream, "_leave_target", None) is None
                         else int(stream._leave_target)),
        "recall_path": [int(x) for x in getattr(
            getattr(stream, "_last_recall", None), "path", []) or []],
        "recall_target": (None if getattr(stream, "_last_recall_target", None) is None
                          else int(stream._last_recall_target)),
        "recall_guidance": bool(getattr(stream, "use_recall_guidance", False)),
        "recall_hit": getattr(stream, "_last_recall_hit", None),
        "recall_prediction": (None if getattr(stream, "_recall_prediction", None) is None
                              else int(stream._recall_prediction)),
        "recall_rewired": int(getattr(stream, "_last_recall_rewired", 0)),
        "focus": round(float(getattr(getattr(stream, "focus", None),
                                    "level", 0.0)), 4),
        "memory_prior_top": getattr(getattr(stream, "memory_prior", None),
                                    "peak", lambda: None)(),
        "memory_prior_hit": bool(getattr(
            getattr(stream, "memory_prior", None), "hit", lambda _x: False)(
                getattr(stream, "detector", None) and
                getattr(stream.detector, "current_attractor", None))),
        "action_values": ({str(k): round(float(v), 5)
                           for k, v in getattr(
                               getattr(stream, "action_values", None),
                               "value", {}).items()}
                          if getattr(stream, "use_action_values", False) else None),
    }


class ExperienceLedger:
    def __init__(self, path: str | Path = PATH):
        self.path = Path(path)

    def append(self, pre: dict, post: dict, action: str,
               heard: Optional[str] = None) -> dict:
        rec = {
            "t": time.time(),
            "pre": pre,
            "action": str(action),
            "post": post,
            "outcome": {
                "energy_delta": round(float(post["energy"]) - float(pre["energy"]), 6),
                "tension_delta": round(float(post["tension_sum"]) - float(pre["tension_sum"]), 5),
                "transition": pre.get("uid") != post.get("uid"),
            },
            "heard": None if not heard else str(heard)[:200],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def read(self, limit: Optional[int] = None) -> list[dict]:
        if not self.path.exists():
            return []
        rows = []
        with self.path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
        return rows[-limit:] if limit else rows
