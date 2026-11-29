"""代谢运行配置（2026-11-29）。

默认关；只有 data/state/metabolism.json 显式 enabled 才启用。
参数有副本证据：cost=0.005 / recover=0.002 / fresh=0.004 时，
2000 步 energy 0.74→0.96，leave/disp 与 baseline 相同。
"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {
    "enabled": False,
    "cost": 0.02,
    "recover": 0.001,
    "fresh": 0.005,
    "floor": 0.05,
    "homeostatic": False,
}


def load(path: str = "data/state/metabolism.json") -> dict:
    out = dict(DEFAULTS)
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out
    if not isinstance(data, dict):
        return out
    if "enabled" in data:
        out["enabled"] = bool(data["enabled"])
    if "homeostatic" in data:
        out["homeostatic"] = bool(data["homeostatic"])
    for k in ("cost", "recover", "fresh", "floor"):
        if k in data:
            try:
                out[k] = float(data[k])
            except (TypeError, ValueError):
                pass
    return out
